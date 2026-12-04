# One-dimensional adaptive rejection sampling. All hull heights are log densities.
initial_points <- function(domain) {
    a <- domain[1]; b <- domain[2]
    if (all(is.finite(domain))) return(a + (b - a) * (1:7) / 8)
    offsets <- c(0.125, 0.25, 0.5, 1, 2, 4, 8)
    if (is.finite(a)) return(a + offsets)
    if (is.finite(b)) return(b - rev(offsets))
    c(-4, -2, -1, 0, 1, 2, 4)
}

build_hull <- function(x, h, domain, dlog) {
    k <- length(x)
    secant <- diff(h) / diff(x)
    tol <- 1e-9 * (1 + max(abs(secant)))
    if (any(diff(secant) > tol)) stop("Log-concavity violated between support points")
    if (is.null(dlog)) {
        # A secant extrapolated outside its two knots bounds a concave curve above.
        left <- c(domain[1], x)
        right <- c(x, domain[2])
        # Interval 1 uses the next secant backwards. Other intervals use the previous one forwards.
        anchor <- c(1L, 2L, seq.int(2L, k - 1L), k)
        slope <- c(secant[1], secant[2], secant[seq_len(k - 2L)], secant[k - 1L])
    } else {
        slope <- dlog(x)
        if (!is.numeric(slope) || length(slope) != k || any(!is.finite(slope)))
            stop("dlog must return a finite log-density derivative for each point")
        if (any(slope[-k] < secant - tol | slope[-1L] > secant + tol))
            stop("Log-concavity or log-density derivative check failed")
        gap <- slope[-k] - slope[-1L]
        # Parallel tangents have the same height for a genuinely linear piece.
        frac <- rep(0.5, k - 1L)
        curved <- gap > 0
        frac[curved] <- (secant[curved] - slope[-1L][curved]) / gap[curved]
        cuts <- x[-k] + diff(x) * pmin(1, pmax(0, frac))
        left <- c(domain[1], cuts)
        right <- c(cuts, domain[2])
        anchor <- seq_len(k)
    }
    if ((!is.finite(left[1]) && slope[1] <= 0) ||
        (!is.finite(tail(right, 1)) && tail(slope, 1) >= 0))
        stop("Unbounded tail: choose initial points spanning the mode")
    width <- right - left
    # Integrate each exponential from its high end, avoiding overflow and cancellation.
    flat <- slope == 0
    high <- ifelse(slope > 0, right, left)
    mass <- rep(-Inf, length(slope))
    positive <- width > 0
    mass[flat & positive] <- h[anchor[flat & positive]] + log(width[flat & positive])
    i <- which(!flat & positive)
    mass[i] <- h[anchor[i]] + slope[i] * (high[i] - x[anchor[i]]) +
        log(-expm1(-abs(slope[i]) * width[i])) - log(abs(slope[i]))
    if (!is.finite(max(mass))) stop("Envelope mass is not finite")
    list(left=left, right=right, width=width, slope=slope, anchor=anchor,
         weight=exp(mass - max(mass)))
}

draw_proposal <- function(hull) {
    j <- sample.int(length(hull$weight), 1, prob=hull$weight)
    s <- hull$slope[j]
    if (s == 0) return(c(j, runif(1, hull$left[j], hull$right[j])))
    offset <- -log1p(runif(1) * expm1(-abs(s) * hull$width[j])) / abs(s)
    value <- if (s > 0) hull$right[j] - offset else hull$left[j] + offset
    c(j, value)
}

ars <- function(density, domain=c(-Inf, Inf), n=1L, initial=NULL, dlog=NULL, log_density=FALSE) {
    if (!is.numeric(n) || length(n) != 1L || !is.finite(n) || n < 0 ||
        n != floor(n) || n > .Machine$integer.max) stop("n must be a nonnegative integer")
    if (!is.numeric(domain) || length(domain) != 2L || anyNA(domain) ||
        domain[1] >= domain[2]) stop("domain must contain two increasing bounds")
    if (is.expression(density) || is.language(density)) {
        expr <- density
        caller <- parent.frame()
        density <- function(x) eval(expr, envir=list(x=x), enclos=caller)
    }
    if (!is.function(density)) stop("density must be a vectorized function or expression in x")
    if (!is.logical(log_density) || length(log_density) != 1 || is.na(log_density))
        stop("log_density must be TRUE or FALSE")
    log_at <- function(x) {
        y <- density(x)
        if (!is.numeric(y) || length(y) != length(x) || anyNA(y) || any(y == Inf))
            stop("Density must return a numeric value for every input point")
        if (log_density) return(y)
        if (any(y < 0)) stop("Density cannot be negative")
        log(y)
    }
    x <- if (is.null(initial)) initial_points(domain) else sort(initial)
    if (!is.numeric(x) || length(x) < 3 || any(!is.finite(x)) || anyDuplicated(x) ||
        min(x) <= domain[1] || max(x) >= domain[2]) stop("Provide at least three distinct interior points")
    h <- log_at(x)
    if (any(!is.finite(h))) stop("Choose initial points with positive finite density, or supply log_density=TRUE")
    hull <- build_hull(x, h, domain, dlog)
    draws <- numeric(n)
    count <- 0L
    proposals <- 0
    while (count < n) {
        proposals <- proposals + 1
        if (proposals > 1000 + 100 * n) stop("Too many rejected proposals; check support and initial points")
        point <- draw_proposal(hull)
        j <- as.integer(point[1]); value <- point[2]
        a <- hull$anchor[j]
        upper <- h[a] + hull$slope[j] * (value - x[a])
        threshold <- upper + log(runif(1))
        i <- findInterval(value, x)
        lower <- -Inf
        if (i > 0L && i < length(x)) {
            lower <- h[i] + (h[i + 1L] - h[i]) * (value - x[i]) / (x[i + 1L] - x[i])
        }
        accepted <- threshold <= lower
        if (!accepted) {
            actual <- log_at(value)
            eps <- 1e-8 * (1 + abs(upper))
            if (actual > upper + eps || actual < lower - eps)
                stop("Log-concavity violated at a proposed point")
            accepted <- threshold <= actual
            if (!accepted && is.finite(actual) && !(value %in% x)) {
                x <- append(x, value, after=i)
                h <- append(h, actual, after=i)
                hull <- build_hull(x, h, domain, dlog)
            }
        }
        if (accepted) {
            count <- count + 1L
            draws[count] <- value
        }
    }
    draws
}

test <- function(output_dir=".") {
    set.seed(2680)
    n <- 5000L
    normal <- ars(dnorm, c(-Inf, Inf), n)
    exponential <- ars(dexp, c(0, Inf), n)
    gamma <- ars(function(x) dgamma(x, shape=3, log=TRUE), c(0, Inf), n,
                 dlog=function(x) 2/x - 1, log_density=TRUE)
    uniform <- ars(expression(rep(1, length(x))), c(2, 3), n)
    report <- function(name, values, ok) {
        cat(sprintf("%s: %s mean=%.5f sd=%.5f\n", name, if (ok) "PASS" else "FAIL",
                    mean(values), sd(values)))
        ok
    }
    compare <- function(name, values, mu, sigma, q) {
        # Mean standard error and binomial errors at the 10%, 50% and 90% quantiles.
        p <- c(0.1, 0.5, 0.9)
        empirical <- vapply(q, function(t) mean(values <= t), numeric(1))
        report(name, values, abs(mean(values) - mu) < 5*sigma/sqrt(n) &&
               abs(sd(values) - sigma) < 0.09*sigma &&
               all(abs(empirical - p) < 5*sqrt(p*(1-p)/n)))
    }
    p <- c(0.1, 0.5, 0.9)
    checks <- c(compare("NORMAL", normal, 0, 1, qnorm(p)),
                compare("EXPONENTIAL", exponential, 1, 1, qexp(p)),
                compare("GAMMA_TANGENTS", gamma, 3, sqrt(3), qgamma(p, shape=3)),
                compare("FLAT_DENSITY", uniform, 2.5, 1/sqrt(12), qunif(p, 2, 3)))
    grid <- seq(-3, 3, length.out=151)
    x <- c(-2, 0, 2); h <- dnorm(x, log=TRUE)
    hull <- build_hull(x, h, c(-Inf, Inf), NULL)
    j <- findInterval(grid, hull$left)
    u <- h[hull$anchor[j]] + hull$slope[j] * (grid - x[hull$anchor[j]])
    gap <- u - dnorm(grid, log=TRUE)
    checks <- c(checks, report("UPPER_BOUND", gap, all(gap >= -1e-12)))
    errors <- c(inherits(try(ars(dnorm, n=-1), silent=TRUE), "try-error"),
                inherits(try(ars(dnorm, c(2, 1)), silent=TRUE), "try-error"),
                inherits(try(ars(function(x) dnorm(x-3) + dnorm(x+3), n=100), silent=TRUE), "try-error"))
    checks <- c(checks, report("INVALID_INPUTS", as.integer(errors), all(errors)))
    if (!all(checks)) stop("Sampling self-test failed")
    writeLines(format(normal, digits=16), file.path(output_dir, "normal_samples.txt"))
    invisible(TRUE)
}

if (sys.nframe() == 0L) test()

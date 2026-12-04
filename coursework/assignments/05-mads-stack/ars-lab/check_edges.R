source("ars.R")
# Extreme unnormalized log weights should cancel when proposal segments are normalized.
for (offset in c(-1000, 1000)) {
    set.seed(91)
    density <- function(x) offset - (x - 20)^2 / 2
    v <- ars(density, n=2500, initial=c(17, 19, 20, 23), log_density=TRUE)
    stopifnot(abs(mean(v) - 20) < 0.1, abs(sd(v) - 1) < 0.09)
    cat(sprintf("OFFSET_%d: PASS mean=%.5f sd=%.5f\n", offset, mean(v), sd(v)))
}

# Initial knots miss the dip: the sampler must notice when it later evaluates the target.
set.seed(91)
dipped <- function(x) -x^2/2 - 8 * (x > 0.7 & x < 1.2)
msg <- tryCatch({
    ars(dipped, c(-3, 3), n=3000, initial=c(-2, 0, 2), log_density=TRUE)
    ""
}, error=function(e) conditionMessage(e))
stopifnot(identical(msg, "Log-concavity violated at a proposed point"))
cat("LATE_CONCAVITY_CHECK: PASS\n")

# Check the direction of the bound on an asymmetric, irregular grid using both constructions.
knots <- c(-3, -1.7, -0.1, 0.6, 2.9)
grid <- seq(-6, 5, length.out=2001)
for (dlog in list(NULL, function(x) -x)) {
    h <- dnorm(knots, log=TRUE)
    hull <- build_hull(knots, h, c(-Inf, Inf), dlog)
    j <- findInterval(grid, hull$left)
    upper <- h[hull$anchor[j]] + hull$slope[j] * (grid - knots[hull$anchor[j]])
    stopifnot(all(upper >= dnorm(grid, log=TRUE) - 1e-11))
}
cat("IRREGULAR_HULLS: PASS\n")

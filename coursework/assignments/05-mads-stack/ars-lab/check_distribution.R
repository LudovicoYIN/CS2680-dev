# Compare any implementation exposing ars(density, domain, n) with exact truncated CDFs.
args <- commandArgs(trailingOnly=TRUE)
if (length(args) != 2L) stop("Usage: Rscript check_distribution.R IMPLEMENTATION.R normal|beta|exponential|uniform")
source(args[1])
cases <- list(
    normal=list(function(x) dnorm(x, 2, 0.7), function(x) pnorm(x, 2, 0.7), c(-1, 5)),
    beta=list(function(x) dbeta(x, 2, 5), function(x) pbeta(x, 2, 5), c(0, 1)),
    exponential=list(function(x) dexp(x, rate=1.7), function(x) pexp(x, rate=1.7), c(0, 6)),
    uniform=list(function(x) dunif(x, 2, 3), function(x) punif(x, 2, 3), c(2, 3))
)
case <- cases[[args[2]]]
if (is.null(case)) stop("Unknown distribution")
set.seed(9138)
n <- 2000L
bounds <- case[[3]]
values <- ars(case[[1]], bounds, n=n)
if (length(values) != n || !is.numeric(values) || any(!is.finite(values)) ||
    any(values < bounds[1] | values > bounds[2])) stop("Sample count, type or support is wrong")
cdf <- case[[2]]
mass <- diff(cdf(bounds))
uniformized <- sort((cdf(values) - cdf(bounds[1])) / mass)
j <- seq_len(n)
distance <- max(j/n - uniformized, uniformized - (j-1)/n)
# Two-sided DKW bound, family-wise false alarm probability at most 1% across four cases.
limit <- sqrt(log(2 * length(cases) / 0.01) / (2*n))
cat(sprintf("%s %s D=%.5f limit=%.5f N=%d\n", args[2],
            if (distance <= limit) "PASS" else "FAIL", distance, limit, n))
quit(status=as.integer(distance > limit))

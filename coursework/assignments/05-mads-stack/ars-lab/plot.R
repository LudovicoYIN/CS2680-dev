# Run Rscript ars.R first, then run this script in the same directory.
source("ars.R")
samples <- scan("normal_samples.txt", quiet=TRUE)
knots <- c(-1.5, 0, 1.5)
height <- dnorm(knots, log=TRUE)
hull <- build_hull(knots, height, c(-Inf, Inf), function(x) -x)
grid <- seq(-3.2, 3.2, length.out=450)
j <- findInterval(grid, hull$left)
upper <- height[hull$anchor[j]] + hull$slope[j] * (grid - knots[hull$anchor[j]])
png("normal-hull.png", width=1260, height=560, res=130, type="cairo", family="Noto Sans CJK SC")
par(mfrow=c(1,2), mar=c(4, 4.1, 2.7, 0.8))
plot(grid, dnorm(grid, log=TRUE), type="l", lwd=2.5, xlab="x", ylab="对数密度",
     main="第一次提议所用的上界与下界", ylim=c(-6.2, -0.5))
lines(grid, upper, col="#ab492b", lwd=2)
lines(knots, height, col="#18756c", lty=2, lwd=2)
points(knots, height, pch=16)
legend("bottom", c("目标对数密度", "切线上界", "弦下界"),
       col=c("black", "#ab492b", "#18756c"), lty=c(1,1,2), lwd=2, bty="n", cex=0.86)
hist(samples, breaks=45, probability=TRUE, col="#99cfc7", border="white",
     xlab="样本取值", ylab="概率密度", main=sprintf("%s 个已接受的样本", length(samples)))
curve(dnorm(x), add=TRUE, col="#923913", lwd=2.5)
legend("topright", "标准正态密度", col="#923913", lty=1, lwd=2, bty="n", cex=0.86)
invisible(dev.off())

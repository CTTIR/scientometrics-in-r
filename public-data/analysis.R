d <- read.csv("records.csv")
stopifnot(!anyDuplicated(d$doi), all(complete.cases(d)))
result <- data.frame(First = d$first, Year = d$year,
                     Authors = d$authors, References = d$references)
write.csv(result, "results.csv", row.names = FALSE)
print(result)
png("comparison.png", width = 1680, height = 870, res = 175,
    bg = "#f4f7f8", pointsize = 12)
par(mar = c(4, 5, 3, 1), las = 1, fg = "#355670",
    col.lab = "#153451", col.axis = "#355670", col.main = "#153451",
    bty = "l", mgp = c(2.8, .75, 0))
ink <- c("#126577", "#be5429", "#5847a3")
plot(result$Authors, result$References, xlim = c(2, 32), ylim = c(0, 145),
     xlab = "Authors on the record", ylab = "Deposited references",
     main = "Eight papers from the imaging reading list",
     pch = 21, cex = 2, bg = ink[1], col = "white")
text(result$Authors, result$References, paste(d$first, d$year),
     pos = 4, offset = 1, cex = .78, col = "#153451")
invisible(dev.off())

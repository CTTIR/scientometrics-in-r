library(jsonlite)
ids <- read.csv("records.csv")$doi
get_work <- function(id) {
  Sys.sleep(1)
  m <- fromJSON(paste0("https://api.crossref.org/works/", id))$message
  stopifnot(tolower(m$DOI) == id)
  data.frame(doi = id, year = m$published[["date-parts"]][1, 1],
             first = m$author$family[1], authors = nrow(m$author),
             references = m[["reference-count"]])
}
fresh <- do.call(rbind, lapply(ids, get_work))
write.csv(fresh, "refreshed.csv", row.names = FALSE)
print(all.equal(read.csv("records.csv"), fresh))

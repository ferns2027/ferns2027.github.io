# Build the Tadami fern and lycophyte tables from the Tadami Town Plant List,
# with scientific names resolved to PPG II using taxastand.
#
#   Rscript --vanilla scripts/build_tadami_fern_list.R [plant-list.pdf]
#
# Without an argument the PDF is downloaded. --vanilla skips renv, so that
# taxastand comes from your own library and stays out of the site's renv.lock.
# Needs taxastand (>= 2.0.0.9000) and `pdftotext` (poppler).
#
# Writes data/_tadami-ferns-en.md and data/_tadami-ferns-ja.md, which the
# pre-excursion pages include. Run from the project root.

library(taxastand)

pdf_url <- "https://www.tadami-buna.jp/img/file231.pdf"
ppg_version <- "v2.1.2"

# Japanese family name = scientific name, in the order used on the site
families <- c(
  "ヒカゲノカズラ科" = "Lycopodiaceae",
  "イワヒバ科" = "Selaginellaceae",
  "トクサ科" = "Equisetaceae",
  "ハナヤスリ科" = "Ophioglossaceae",
  "ゼンマイ科" = "Osmundaceae",
  "コケシノブ科" = "Hymenophyllaceae",
  "キジノオシダ科" = "Plagiogyriaceae",
  "イノモトソウ科" = "Pteridaceae",
  "コバノイシカグマ科" = "Dennstaedtiaceae",
  "ナヨシダ科" = "Cystopteridaceae",
  "チャセンシダ科" = "Aspleniaceae",
  "イワデンダ科" = "Woodsiaceae",
  "ヒメシダ科" = "Thelypteridaceae",
  "メシダ科" = "Athyriaceae",
  "コウヤワラビ科" = "Onocleaceae",
  "シシガシラ科" = "Blechnaceae",
  "オシダ科" = "Dryopteridaceae",
  "ウラボシ科" = "Polypodiaceae"
)

# Manual matches, by Japanese name: the name to look up in PPG II instead of
# the one in the PDF
manual <- c(
  # Errors in the PDF
  "ノキシノブ" = "Lepisorus thunbergianus Ching", # listed as L. annuifrons
  "ミヤマイタチシダ" = "Dryopteris sabaei (Franch. & Sav.) C.Chr.",
  "ヤマソテツ" = "Plagiogyria matsumureana (Makino) Makino",
  # Names that taxastand does not match by itself
  "ホソバトウゲシバ" = "Huperzia serrata (Thunb.) Trevis.",
  "エゾフユノハナワラビ" = "Sceptridium robustum Lyon",
  "ヤマドリゼンマイ" = paste(
    "Osmundastrum cinnamomeum subsp. asiaticum",
    "(Fernald) Fraser-Jenk. ex J.H.Xue, Chepinoga & K.P.Ma"
  ),
  "イヌシダ" = "Sitobolium hirsutum (Sw.) L.A.Triana & Sundue",
  "アオハリガネワラビ" = "Coryphopteris japonica (Baker) L.J.He & X.C.Zhang",
  "ミゾシダ" = "Leptogramma mollissima (Fisch. ex Kunze) Ching",
  "ヒメワラビ" = "Macrothelypteris oligophlebia (Baker) Ching",
  "ホソバイヌワラビ" = "Athyrium iseanum Rosenst.",
  "オニヤブソテツ" = "Cyrtomium falcatum subsp. falcatum",
  "ツヤナシイノデ" = "Polystichum ovatopaleaceum (Kodama) Sa.Kurata",
  # PPG II treats var. glabrum as a synonym of Diplazium x takamiyae
  "ミヤマシダ" = "Diplazium sibiricum var. glabrum (Tagawa) Sa.Kurata"
)

# Read the list -----------------------------------------------------------

pdf <- commandArgs(trailingOnly = TRUE)[1]
if (is.na(pdf)) {
  pdf <- tempfile(fileext = ".pdf")
  download.file(pdf_url, pdf, mode = "wb", quiet = TRUE)
}
text <- system2("pdftotext", c("-layout", shQuote(pdf), "-"), stdout = TRUE)

# Numbered rows: number, (family), Japanese name, scientific name
row_pattern <- "^\\s*(\\d+)\\s+(?:(\\S+科)\\s+)?(\\S+)\\s+([A-Z].*?)(?:\\s{2,}|$)"
family_pattern <- "^\\s*(?:\\d+\\s+)?(\\S+科)\\s"

# A family name applies until the next one; it may be on a line of its own
family <- NA
rows <- list()
for (line in text) {
  found <- regmatches(line, regexec(family_pattern, line, perl = TRUE))[[1]]
  if (length(found) > 0) {
    if (found[2] %in% names(families)) {
      family <- found[2]
    } else if (length(rows) > 0) {
      break # first seed plant family: the ferns are done
    }
  }
  row <- regmatches(line, regexec(row_pattern, line, perl = TRUE))[[1]]
  if (length(row) > 0 && !is.na(family)) {
    rows[[length(rows) + 1]] <- data.frame(
      number = as.integer(row[2]), family_ja = family,
      ja = row[4], pdf_name = trimws(row[5])
    )
  }
}
ferns <- do.call(rbind, rows)

stopifnot(
  "Entries were missed; check the PDF layout" =
    all(diff(ferns$number) == 1),
  "Families are missing" = all(names(families) %in% ferns$family_ja),
  "A manual match has no entry in the PDF" = all(names(manual) %in% ferns$ja)
)

# Resolve names -----------------------------------------------------------

ferns$query <- ferns$pdf_name
use_manual <- ferns$ja %in% names(manual)
ferns$query[use_manual] <- manual[ferns$ja[use_manual]]

ppg <- ts_load_ref("ppg", version = ppg_version)
resolved <- ts_resolve_names(unique(ferns$query), ppg)
matched <- match(ferns$query, resolved$query)
ferns$name <- resolved$resolved_name[matched]

unresolved <- ferns[is.na(ferns$name), ]
if (nrow(unresolved) > 0) {
  print(unresolved[c("ja", "query")], row.names = FALSE)
  stop("Names not resolved; add them to `manual`")
}

message("Matches to check:")
print(
  cbind(
    ferns[c("ja", "pdf_name", "name")],
    type = resolved$match_type[matched]
  )[resolved$needs_review[matched], ],
  row.names = FALSE
)

# Tidy the form of some names
ferns$name <- sub(
  "^(\\S+) (\\S+) subsp\\. \\2 (\\(.+)$", "\\1 \\2 \\3", ferns$name
) # autonym with the species author after it
ferns$name <- sub("Tgawa", "Tagawa", ferns$name) # typo in PPG II v2.1.2
hybrid <- grepl(" x ", ferns$pdf_name) & !grepl("×", ferns$name)
ferns$name[hybrid] <- sub(" ", " × ", ferns$name[hybrid])

# Write tables ------------------------------------------------------------

italicize <- function(x) {
  x <- sub("^([A-Z][a-z]+) ([a-z-]+)", "*\\1 \\2*", x)
  x <- sub("^([A-Z][a-z]+) × ([a-z-]+)", "*\\1* × *\\2*", x)
  gsub("\\b(var\\.|subsp\\.|f\\.) ([a-z-]{3,})", "\\1 *\\2*", x)
}

write_table <- function(path, header, family, names) {
  writeLines(c(
    "<!-- Generated by scripts/build_tadami_fern_list.R -->", "",
    "::: {.family-table}", header, "|:---|:------|",
    paste("|", family, "|", names, "|"), ":::"
  ), path, useBytes = TRUE)
}

by_family <- split(ferns, factor(ferns$family_ja, levels = names(families)))

write_table(
  "data/_tadami-ferns-en.md", "| Family | Scientific name |", families,
  # Infraspecific taxa can share an accepted name, so drop duplicates
  sapply(by_family, \(x) paste(italicize(unique(x$name)), collapse = "<br>"))
)
write_table(
  "data/_tadami-ferns-ja.md", "| 科 | 和名 |", names(families),
  sapply(by_family, \(x) paste(x$ja, collapse = "、"))
)

message(sprintf(
  "Wrote %d entries in %d families", nrow(ferns), length(families)
))

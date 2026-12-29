#!/usr/bin/env Rscript

# Render the multilingual website with optional CI site URL injection.
normalize_site_url <- function(url) {
  if (!nzchar(url)) {
    return(url)
  }

  # Avoid double slashes when babelquarto appends language subpaths.
  sub("/+$", "", url)
}

# Workaround for babelquarto (websites only): its hreflang tags point to
# e.g. /ja/about.ja.html, but the rendered page is /ja/about.html.
fix_hreflang_links <- function(site_dir = "_site") {
  pages <- list.files(
    site_dir,
    pattern = "[.]html$",
    recursive = TRUE,
    full.names = TRUE
  )

  for (page in pages) {
    html <- readLines(page, warn = FALSE, encoding = "UTF-8")
    fixed <- sub(
      '(<link rel="alternate" hreflang="([^"]+)" href="[^"]*)[.]\\2[.]html"',
      '\\1.html"',
      html,
      perl = TRUE
    )
    if (!identical(html, fixed)) {
      writeLines(fixed, page, useBytes = TRUE)
    }
  }
}

main <- function() {
  if (!requireNamespace("babelquarto", quietly = TRUE)) {
    stop(
      "Package 'babelquarto' is required. Install with ",
      "install.packages('babelquarto', repos = c('https://ropensci.r-universe.dev',",
      " 'https://cloud.r-project.org'))"
    )
  }

  site_url <- Sys.getenv("BABELQUARTO_CI_URL", unset = "")
  site_url <- normalize_site_url(site_url)
  options("babelquarto.quiet" = TRUE)

  if (nzchar(site_url)) {
    message("Rendering with site_url: ", site_url)
    babelquarto::render_website(project_path = ".", site_url = site_url)
  } else {
    message("Rendering without explicit site_url (local preview mode).")
    babelquarto::render_website(project_path = ".")
  }

  fix_hreflang_links()
}

main()

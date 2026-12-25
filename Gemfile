source "https://rubygems.org"

# CI/Vercel: Ruby 2.7+ 필수 (google-protobuf >= 3.25.5 보안 패치)
ruby ">= 2.7.0"

gem "jekyll", "~> 4.4.1"

group :jekyll_plugins do
  gem "jekyll-feed", "~> 0.18"
  gem "jekyll-sitemap", "~> 1.4"
  gem "jekyll-seo-tag", "~> 2.9"
  # Replaces vercel.json `redirects` block when serving from GitHub Pages.
  # See scripts/convert_vercel_redirects_to_jekyll.py for the migration.
  gem "jekyll-redirect-from", "~> 0.17"
end

# Performance
gem "webrick", "~> 1.8"

# Ruby 3.4+ removed these from default gems (required by Jekyll)
gem "csv"
gem "base64"
gem "bigdecimal"
gem "logger"

# Security: CVE fix for protobuf DoS (Dependabot alert #8)
gem "google-protobuf", ">= 3.25.5"

# Keep Dart Sass for @use in post-page.scss. Converter 2.x uses LibSass.
gem "jekyll-sass-converter", "~> 3.1"

# Fix: sass-embedded 1.58.3 breaks on Ruby 3.3+ (FileUtils::URI error)
gem "sass-embedded", "~> 1.109"

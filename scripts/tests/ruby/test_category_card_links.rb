# frozen_string_literal: true
require 'minitest/autorun'
require 'jekyll'

class CategoryCardLinksTest < Minitest::Test
  ROOT = File.expand_path('../../..', __dir__)

  def card_target(file, name, baseurl = '')
    source = File.read(File.join(ROOT, file))
    href = source.match(/<a href="([^"]*)" class="category-card card">/)[1]
    site = Jekyll::Site.new(Jekyll.configuration('source' => ROOT, 'baseurl' => baseurl, 'quiet' => true))
    Liquid::Template.parse(href).render!({ 'cat' => { 'name' => name } },
      filters: [Jekyll::Filters], registers: { site: site })
  end

  def test_certification_cards_reach_existing_standalone_page
    %w[index.html categories.html].each do |file|
      assert_equal '/certifications/', card_target(file, 'certifications'), file
    end
  end

  def test_certification_cards_keep_subpath_deployments
    %w[index.html categories.html].each do |file|
      assert_equal '/blog/certifications/', card_target(file, 'certifications', '/blog'), file
    end
  end

  def test_regular_categories_keep_their_existing_anchors
    assert_equal '/categories/#security', card_target('index.html', 'security')
    assert_equal '/blog/categories/#security', card_target('index.html', 'security', '/blog')
    assert_equal '#security', card_target('categories.html', 'security')
  end
end

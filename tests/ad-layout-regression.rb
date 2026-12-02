require 'liquid'
root = ARGV.fetch(0)
class EmptyInclude < Liquid::Tag
  def render(context); ''; end
end
Liquid::Template.register_tag('include', EmptyInclude)
read = ->(p) { File.read(File.join(root,p)) }
prefix = read.call('_layouts/default.html').split('<!DOCTYPE html>').first
fragment = prefix + read.call('_includes/head.html') + read.call('_includes/footer.html') + read.call('_includes/adsense.html')
failures=[]
[['home',true],['category',true],['post',true],['post',false]].each do |layout,enabled|
  html=Liquid::Template.parse(fragment).render!({'page'=>{'layout'=>layout},'site'=>{'google_adsense'=>enabled ? 'ca-pub-test' : '', 'author'=>{}}, 'include'=>{}})
  scripts=html.scan(/src="[^"]*(?:adsense-init|ad-optimizer)\.js"/).length
  slots=html.scan(/class="adsbygoogle"/).length
  client=html.include?('data-adsense-client="ca-pub-test"')
  expected=layout=='post' && enabled
  ok=expected ? scripts==2 && slots==1 && client : scripts==0 && slots==0 && !client
  failures << "#{layout}/#{enabled}: scripts=#{scripts}, slots=#{slots}, client=#{client}" unless ok
end
failures << 'site header unprotected' unless read.call('_includes/header.html').include?('site-header google-anno-skip')
failures << 'post header unprotected' unless read.call('_layouts/post.html').include?('post-header google-anno-skip')
failures << 'TOC ad remains' if read.call('_layouts/post.html').include?('word_count > 500')
%w[_sass/_base.scss _sass/_post.scss].each {|p| failures << "#{p} hides annotation" if read.call(p).include?('[class*="google-anno-skip"]')}
failures << 'ad init precached' if read.call('sw.js').include?("  '/assets/js/adsense-init.js',")
abort(failures.join("\n")) unless failures.empty?
puts 'PASS: four Liquid ad conditions and header/CSS/TOC/cache guards (partial template rendering; includes stubbed)'

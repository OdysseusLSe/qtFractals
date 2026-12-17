"""
<style>
img {
	max-width: 100%;
	max-height: 100%;
}
</style>
"""
import markdown

markdown.markdownFromFile(input='README.md', output='README.html')

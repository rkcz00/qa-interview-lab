import assert from 'node:assert/strict'
import test from 'node:test'
import { anchorId, inlineMarkdown, markdownBlocks } from '../src/learning/markdown.ts'

test('technical Markdown keeps paragraphs, tables, lists and significant code whitespace', () => {
  const source = '# Title\n\nOne paragraph.\nSecond line.\n\n- first\n- second\n\n1. one\n2. two\n\n| Code | Result |\n| --- | --- |\n| `2` | int |\n\n```python\nif True:\n    print("text")\n```\n\n```output\ntext\n```'
  const blocks = markdownBlocks(source)
  assert.deepEqual(blocks.map(block => block.kind), ['heading', 'paragraph', 'list', 'list', 'table', 'code', 'code'])
  assert.deepEqual(blocks[5], { kind: 'code', language: 'python', text: 'if True:\n    print("text")' })
  assert.deepEqual(blocks[4], { kind: 'table', headers: ['Code', 'Result'], rows: [['`2`', 'int']] })
})

test('HTML/JS and dangerous URLs stay inert; HTTPS and internal anchors are explicit links', () => {
  const text = '<script>alert(1)</script> ![x](https://private.invalid/a) [bad](javascript:alert(1)) [html](data:text/html,x) [go](#ru-p01)'
  const tokens = inlineMarkdown(text)
  assert.deepEqual(tokens.filter(token => token.kind === 'link'), [{ kind: 'link', text: 'go', href: '#md-ru-p01' }])
  assert(tokens.some(token => token.kind === 'text' && token.text.includes('<script>')))
  assert(!markdownBlocks(text).some(block => block.kind !== 'paragraph'))
})

test('stable headings have unique safe IDs and optional explicit article anchors', () => {
  const blocks = markdownBlocks('## Начало {#ru-p01}\n\n## Same\n\n## Same')
  assert.deepEqual(blocks.map(block => block.kind === 'heading' ? block.id : ''), ['md-ru-p01', 'md-same', 'md-same-2'])
  assert.equal(anchorId('window.name / body'), 'md-window-name-body')
  assert.deepEqual(markdownBlocks('### First\n\n#### Child').map(block => block.kind === 'heading' ? block.level : 0), [2,3])
  assert.deepEqual(inlineMarkdown('[Boolean Type](https://docs.python.org/3.14/library/stdtypes.html#boolean-type)'),
    [{ kind: 'link', text: 'Boolean Type', href: 'https://docs.python.org/3.14/library/stdtypes.html#boolean-type' }])
  assert.deepEqual(inlineMarkdown('[private](https://name:secret@example.invalid/)'), [{ kind: 'text', text: 'private' }])
})

test('line endings and unclosed fences never interpret code as markup', () => {
  assert.deepEqual(markdownBlocks('```python\r\n# heading\r\n<script>x</script>'), [
    { kind: 'code', language: 'python', text: '# heading\n<script>x</script>' },
  ])
  assert.deepEqual(inlineMarkdown('`<b>safe</b>` **bold**'), [
    { kind: 'code', text: '<b>safe</b>' }, { kind: 'text', text: ' ' }, { kind: 'strong', text: 'bold' },
  ])
})

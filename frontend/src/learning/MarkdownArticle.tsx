import { createElement, useMemo } from 'react'
import { inlineMarkdown, markdownBlocks } from './markdown.ts'

export function InlineText({ text }: { text: string }) {
  return inlineMarkdown(text).map((token, index) => token.kind === 'link' ? <a key={index} href={token.href} rel="noreferrer">{token.text}</a> :
    token.kind === 'code' ? <code key={index}>{token.text}</code> : token.kind === 'strong' ? <strong key={index}>{token.text}</strong> : token.text)
}
export function MarkdownArticle({ source }: { source: string }) {
  const blocks = useMemo(() => markdownBlocks(source), [source])
  return <div className="markdown-article">{blocks.map((block, index) => {
    if (block.kind === 'paragraph') return <p key={index}><InlineText text={block.text} /></p>
    if (block.kind === 'heading') return createElement('h' + block.level, { key: index, id: block.id, tabIndex: -1 }, <InlineText text={block.text} />)
    if (block.kind === 'code') return <pre key={index}><code data-language={block.language}>{block.text}</code></pre>
    if (block.kind === 'list') {
      const items = block.items.map((text, item) => <li key={item}><InlineText text={text} /></li>)
      return block.ordered ? <ol key={index}>{items}</ol> : <ul key={index}>{items}</ul>
    }
    return <div className="article-table" key={index} role="region" aria-label="Таблица учебного материала" tabIndex={0}><table>
      <thead><tr>{block.headers.map((cell, column) => <th key={column} scope="col"><InlineText text={cell} /></th>)}</tr></thead>
      <tbody>{block.rows.map((row, number) => <tr key={number}>{row.map((cell, column) => <td key={column}><InlineText text={cell} /></td>)}</tr>)}</tbody>
    </table></div>
  })}</div>
}

// A deliberately bounded Markdown dialect. HTML/images are text; links allow only HTTPS or local anchors.
export type Inline = { kind: 'text' | 'code' | 'strong'; text: string } | { kind: 'link'; text: string; href: string }
export type Block = { kind: 'paragraph'; text: string } | { kind: 'heading'; level: number; text: string; id: string } |
  { kind: 'code'; language: string; text: string } | { kind: 'list'; ordered: boolean; items: string[] } |
  { kind: 'table'; headers: string[]; rows: string[][] }

export function anchorId(value: string) {
  return 'md-' + value.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}_-]+/gu, '-').replace(/^-+|-+$/gu, '')
}
export function inlineMarkdown(value: string): Inline[] {
  const tokens: Inline[] = [], pattern = /`([^`\n]+)`|\*\*([^*\n]+)\*\*|(?<!!)\[([^\]\n]+)\]\(([^\s)]+)\)/gu
  let start = 0
  for (const match of value.matchAll(pattern)) {
    if (match.index > start) tokens.push({ kind: 'text', text: value.slice(start, match.index) })
    if (match[1]) tokens.push({ kind: 'code', text: match[1] })
    else if (match[2]) tokens.push({ kind: 'strong', text: match[2] })
    else {
      let href: string | null = null
      if (/^#[\p{L}\p{N}_-]+$/u.test(match[4])) href = '#' + anchorId(match[4].slice(1))
      else if (/^https:\/\//u.test(match[4]) && !/[\u0000-\u0020\u007f]/u.test(match[4])) {
        try { const url = new URL(match[4]); if (!url.username && !url.password) href = url.href } catch { /* Invalid links are labels only. */ }
      }
      tokens.push(href ? { kind: 'link', text: match[3], href } : { kind: 'text', text: match[3] })
    }
    start = match.index + match[0].length
  }
  if (start < value.length) tokens.push({ kind: 'text', text: value.slice(start) })
  return tokens
}
function cells(line: string) { return line.trim().replace(/^\||\|$/gu, '').split(/(?<!\\)\|/u).map(cell => cell.trim().replace(/\\\|/gu, '|')) }
export function markdownBlocks(source: string): Block[] {
  const lines = source.replace(/\r\n?/gu, '\n').split('\n'), blocks: Block[] = [], ids = new Map<string, number>()
  let fenced = false, firstLevel = 6
  for (const line of lines) {
    if (/^\s*```/u.test(line)) { fenced = !fenced; continue }
    const heading = /^(#{1,6})\s/u.exec(line)
    if (!fenced && heading) firstLevel = Math.min(firstLevel, heading[1].length)
  }
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim()) { i++; continue }
    const fence = /^\s*```([a-zA-Z0-9_-]*)\s*$/u.exec(line)
    if (fence) {
      const body: string[] = []; i++
      while (i < lines.length && !/^\s*```\s*$/u.test(lines[i])) body.push(lines[i++])
      blocks.push({ kind: 'code', language: fence[1], text: body.join('\n') }); if (i < lines.length) i++; continue
    }
    const heading = /^(#{1,6})\s+(.+?)(?:\s+\{#([\p{L}\p{N}_-]+)\})?\s*$/u.exec(line)
    if (heading) {
      const base = anchorId(heading[3] ?? heading[2]), count = (ids.get(base) ?? 0) + 1; ids.set(base, count)
      blocks.push({ kind: 'heading', level: Math.min(heading[1].length - firstLevel + 2, 6), text: heading[2], id: base + (count > 1 ? '-' + count : '') }); i++; continue
    }
    if (line.includes('|') && i + 1 < lines.length && cells(lines[i + 1]).every(cell => /^:?-{3,}:?$/u.test(cell))) {
      const headers = cells(line), rows: string[][] = []; i += 2
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) {
        const row = cells(lines[i++]); rows.push(headers.map((_, index) => row[index] ?? ''))
      }
      blocks.push({ kind: 'table', headers, rows }); continue
    }
    const list = /^\s*(?:(\d+)\.|[-*])\s+(.+)$/u.exec(line)
    if (list) {
      const ordered = Boolean(list[1]), items: string[] = []
      while (i < lines.length) {
        const item = /^\s*(?:(\d+)\.|[-*])\s+(.+)$/u.exec(lines[i])
        if (!item || Boolean(item[1]) !== ordered) break
        items.push(item[2]); i++
      }
      blocks.push({ kind: 'list', ordered, items }); continue
    }
    const paragraph = [line]; i++
    while (i < lines.length && lines[i].trim() && !/^(?:#{1,6}\s|\s*```|\s*(?:\d+\.|[-*])\s)/u.test(lines[i]) &&
      !(lines[i].includes('|') && i + 1 < lines.length && cells(lines[i + 1]).every(cell => /^:?-{3,}:?$/u.test(cell)))) paragraph.push(lines[i++])
    blocks.push({ kind: 'paragraph', text: paragraph.join('\n') })
  }
  return blocks
}

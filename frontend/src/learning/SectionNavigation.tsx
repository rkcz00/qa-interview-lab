import { useState } from 'react'
import type { SectionReadSummary } from '../api/types.ts'
import type { Navigate } from '../auth/NavigationLink.tsx'
import { NavigationLink } from '../auth/NavigationLink.tsx'
import { Button } from '../ui/Button.tsx'
import { learningDestination } from './routing.ts'
import type { LearningLocation } from './routing.ts'
import { learningRu as text } from './texts.ts'

interface Props {
  sections: SectionReadSummary[]
  location: LearningLocation
  navigate: Navigate
  phases: Readonly<Record<string, string>>
  compact?: boolean
}

export function SectionNavigation({ sections, location, navigate, phases, compact = false }: Props) {
  const [expanded, setExpanded] = useState(false)
  const index = sections.findIndex(section => section.section_id === location.sectionId)
  const Heading = compact ? 'h2' : 'h3'
  return <nav className={`section-navigation ${compact ? 'is-compact' : 'is-contents'} ${expanded ? 'is-open' : ''}`} aria-label={text.contents}>
    {compact && <Button variant="secondary" className="section-menu-toggle" aria-expanded={expanded} aria-controls="section-links"
      onClick={() => setExpanded(!expanded)}>Оглавление · раздел {index + 1} из {sections.length}</Button>}
    <div className="section-links" id="section-links">
      <Heading>{text.contents}</Heading>
      <ol>{sections.map(section => <li key={section.section_id}>
        <NavigationLink to={learningDestination(location, section.section_id)} navigate={navigate} current={section.section_id === location.sectionId ? 'page' : undefined}>
          <span lang={location.language}>{section.title}</span>
        </NavigationLink>
        <span className="section-read-state">{phases[section.section_id] === 'read' ? text.marked : phases[section.section_id] === 'pending' ? text.marking : text.sectionUnread}</span>
      </li>)}</ol>
    </div>
  </nav>
}

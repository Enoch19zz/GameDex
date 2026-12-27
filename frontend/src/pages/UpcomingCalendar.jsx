import { useState } from 'react'
import { RequestState } from '../components/CatalogueUI.jsx'
import useCatalogue from '../hooks/useCatalogue.js'
import { linkTo } from '../services/catalogue.js'

const monthLabel = new Intl.DateTimeFormat('en-AU', { month: 'long', year: 'numeric', timeZone: 'UTC' })
const dayLabel = new Intl.DateTimeFormat('en-AU', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })
const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

function utcDate(value) {
  return new Date(`${value}T00:00:00Z`)
}

export function calendarMonth(value) {
  const current = new Date().toISOString().slice(0, 7)
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(value || '') || value < current) return current
  return value
}

function adjacentMonth(month, direction) {
  const date = utcDate(`${month}-01`)
  date.setUTCMonth(date.getUTCMonth() + direction)
  return date.toISOString().slice(0, 7)
}

export default function UpcomingCalendar({ month, platformId, update }) {
  const [selectedDay, setSelectedDay] = useState(null)
  const [year, monthNumber] = month.split('-').map(Number)
  const date = utcDate(`${month}-01`)
  const title = monthLabel.format(date)
  const leadingCells = (date.getUTCDay() + 6) % 7
  const daysInMonth = new Date(Date.UTC(year, monthNumber, 0)).getUTCDate()
  const request = useCatalogue(linkTo('/games/upcoming/calendar', { month: `${month}-01`, platform_id: platformId }))
  const releasesByDay = new Map()
  for (const release of request.data || []) {
    const day = release.release_date
    releasesByDay.set(day, [...(releasesByDay.get(day) || []), release])
  }
  const activeDay = selectedDay || releasesByDay.keys().next().value
  const selectedReleases = releasesByDay.get(activeDay) || []
  const today = new Date().toISOString().slice(0, 10)

  return (
    <section className="release-calendar" aria-labelledby="calendar-heading">
      <div className="calendar-heading">
        <h2 id="calendar-heading" aria-live="polite">{title}</h2>
        <div className="calendar-navigation">
          <button className="button button-outline" type="button" disabled={month === calendarMonth()}
            onClick={() => update({ month: adjacentMonth(month, -1) })}>← Previous<span className="sr-only"> month</span></button>
          <button className="button button-outline" type="button" disabled={month === '9999-12'}
            onClick={() => update({ month: adjacentMonth(month, 1) })}>Next<span className="sr-only"> month</span> →</button>
        </div>
      </div>
      <RequestState request={request} />
      <div className="calendar-grid">
        {weekdays.map((day) => <div className="calendar-weekday" key={day}>{day}</div>)}
        {Array.from({ length: leadingCells }, (_, index) => <div className="calendar-blank" aria-hidden="true" key={index} />)}
        {Array.from({ length: daysInMonth }, (_, index) => {
          const day = index + 1
          const value = `${month}-${String(day).padStart(2, '0')}`
          const releases = releasesByDay.get(value) || []
          const label = `${dayLabel.format(utcDate(value))}, ${releases.length} ${releases.length === 1 ? 'release' : 'releases'}`
          return (
            <button className="calendar-day" key={value} type="button" aria-label={label}
              aria-pressed={activeDay === value} aria-current={today === value ? 'date' : undefined}
              onClick={() => setSelectedDay(value)}>
              <span>{day}</span>
              {releases.length > 0 && <span className="calendar-count" aria-hidden="true">{releases.length}</span>}
              {releases.slice(0, 2).map((game) => <span className="calendar-game" key={game.id}>{game.name}</span>)}
            </button>
          )
        })}
      </div>
      {request.data && (
        <div className="calendar-releases" aria-live="polite">
          {activeDay ? (
            <>
              <h3>{dayLabel.format(utcDate(activeDay))}</h3>
              {selectedReleases.length ? (
                <ul>{selectedReleases.map((game) => <li key={game.id}><a href={`/games/${game.id}`}>{game.name}</a></li>)}</ul>
              ) : <p>No releases listed for this day.</p>}
            </>
          ) : <p>No releases with a specific date are listed for {title}.</p>}
        </div>
      )}
    </section>
  )
}

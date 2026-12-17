// fit-cv fixed resume template (M1-5, FR-08). Structured data only:
// all resume text arrives via json("resume.json") beside this file at
// compile time; nothing data-like is written in this source. A4, single
// column, Libertinus Serif built-ins, 10pt body, 18mm margins, no graphics.
#let data = json("resume.json")
#set page(paper: "a4", margin: 18mm)
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: false, leading: 0.65em, spacing: 0.65em)
#show heading.where(level: 1): it => block(above: 10pt, below: 4pt)[#text(size: 12pt, weight: "bold")[#it.body]]

#align(center)[#text(size: 18pt, weight: "bold")[#data.identity.name]]
#if data.professional_titles.len() > 0 [
  #align(center)[#data.professional_titles.join(" · ")]
]
#align(center)[
  #link("mailto:" + data.identity.email)[#data.identity.email]
  #if data.identity.phone != none [ · #data.identity.phone]
  #if data.identity.location != none [ · #data.identity.location]
  #for l in data.identity.links [ · #link(l.url)[#l.label]]
]

#if data.skills.len() > 0 [
  = TECHNICAL SKILLS
  #data.skills.join(", ")
]

= PROFESSIONAL EXPERIENCE
#for e in data.experience [
  #block(above: 6pt, below: 2pt)[
    #text(weight: "bold")[#e.role] — #e.company
    #h(1fr)
    #e.start_date – #if e.end_date != none [#e.end_date] else [Present]
  ]
  #for f in e.facts [
    - #f
  ]
]

= SELECTED PROJECTS
#for p in data.projects [
  #block(above: 6pt, below: 2pt)[
    #text(weight: "bold")[#p.name]#if p.url != none [ — #link(p.url)[#p.url]]
  ]
  #for f in p.facts [
    - #f
  ]
]

= EDUCATION
#for ed in data.education [
  #text(weight: "bold")[#ed.qualification] — #ed.institution (#ed.graduation_year)
]

#if data.certifications.len() > 0 [
  = CERTIFICATIONS
  #for c in data.certifications [
    #c.name#if c.issuer != none [ — #c.issuer]#if c.year != none [ (#c.year)]
  ]
]

#if data.languages.len() > 0 [
  = LANGUAGES
  #data.languages.map(l => l.name + " (" + l.proficiency + ")").join(", ")
]

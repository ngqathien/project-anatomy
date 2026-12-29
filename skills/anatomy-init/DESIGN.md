---
name: Project anatomy pages
description: A surgical atlas of a software project, for someone who has never seen it
colors:
  bg: "light-dark(#fdfdfc, #14181b)"
  paper: "light-dark(#fff, #1a1f23)"
  raised: "light-dark(#eceeef, #282f34)"
  ink: "light-dark(#1d2226, #e9ebea)"
  mute: "light-dark(#565e63, #a9b0b4)"
  artery: "light-dark(#b3202a, #cf3944)"
  vein: "light-dark(#23539a, #86aee6)"
typography:
  title: {fontFamily: "Gupter", fontSize: "clamp(38px, 4.6vw, 58px)", fontWeight: 500, lineHeight: 1.06}
  heading: {fontFamily: "Gupter", fontSize: "32px", fontWeight: 500, lineHeight: "38px"}
  body: {fontFamily: "Source Serif 4", fontSize: "17px", fontWeight: 400, lineHeight: "26px"}
  control: {fontFamily: "Source Sans 3", fontSize: "16px", fontWeight: 600, lineHeight: "22px"}
  code: {fontFamily: "Source Code Pro", fontSize: "0.875em"}
rounded: {control: "6px", step: "24px"}
---

# Design System: Medical atlas

## Overview
A plate from an anatomy book: white ground, fine rules, one red artery. The map leads and everything else explains it. Chosen by the owner through Impeccable on 29 December 2026. The tokens live in the `<style>` block of `template.html`; `library.html` gets the same block when it is built.

## Colors
- **Red (artery)** is the main path: main steps, the arrows between them, the open screen.
- **Blue (vein)** is a side path: optional steps, their arrows, the focus ring.
- **Ink** is what the reader chose: the chosen goal, the ring around a step, the step numbers.
- Red and blue never mean bad and good. Arrows keep their colour when chosen; everything else fades.

## Layout
- **Table headings stay in view.** Every table keeps its heading row pinned while the reader scrolls. On a phone the first column stays too.
- **The type of project** stands in red display type below the page title, with one plain sentence. It is the first thing to know about a project.
- **Parts nobody asked for** stay in the bar as grey "+ Dive deep". A click opens the request that adds them.
- **Dive deep** has the list of skills on the left and one secret on the right. The secret stands in the display face, the project's own words in a grey mono block, and "without it" and "with it" in one table, row against row.
- **Screens and goals are different levels.** Screens (Understand, Dive deep, Compare, Choose) are text tabs in the ruled bar. Goals belong to one screen, so they sit below its heading as bordered buttons. Never put both in one row.
- Rules divide the page, not boxes. The explanation stands right of the map above 900px and below it on smaller screens.
- On a small screen the page never scrolls by itself.

## Components
- **Steps** are pills: filled is main, dashed border is optional, grey with "+" is an add-on. Buttons are rectangles, so the two cannot be confused.
- **Arrows:** solid is passed on, dashed goes back to fix a problem. The last 30px before a step stays free of labels. Labels are 90% opaque: lower looks like a strike-through.
- **Icons stand left of what they belong to.** The round one beside the chosen step is pale, never filled like a step. In a right column it sits lower, clear of the arrow tip.
- **Chosen buttons** are ink with light text, also under the pointer. Check hover, focus and press on a chosen button, not only on a plain one.
- **Links to other sites** open in a new tab and say so on hover. Links between our own pages stay in the same tab, so Back works.
- **Counts** sit in a round badge, never as loose text.
- **Library:** rows, not cards. Filters show how many projects each would leave.

## Motion
160ms ease-out for feedback. One longer motion: a chosen route is drawn from first step to last, in 0.7s. The next click stops it. All of it is off with reduced motion.

## Do's and Don'ts
- Do write headings that make sense alone. Don't point back at the one before ("When it does not").
- Do set reading text in the serif, and controls, map and tables' headings in the sans.
- Do draw icons as SVG, and keep touch targets at 44px or more.
- Don't add a label above a heading, a gradient, a glow, or a card inside a card.

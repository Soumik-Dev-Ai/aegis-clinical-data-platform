# ADR-011 · Separate the public explanation from the working application

[Decision index](README.md) · [Detailed specification](../03-motion.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

The owner wants a distinctive 3D identity, an explanatory guide and a direct feature directory without cluttering analytical work.

## Decision

Use a separate landing page, guide and Home with five routes. Target React, TypeScript and Vite. Use accessible primitives, Motion or CSS for feedback, and a deferred Three.js scene for autonomous, redirectable drift. Keep readable HTML independent of graphics.

## Alternatives considered

A single marketing page cannot provide a stable guide URL and distinct workspace. Permanent canvases per feature increase rendering load. A fixed rotation does not satisfy independent changing motion.

## Consequences and checks

Test keyboard and touch, explicit pause, slow hardware, fallback, both themes and layout stability. Candidate libraries such as TanStack Query/Table, React Hook Form, Zod, Recharts, Radix, Tailwind and Lucide require a concrete need. Client validation never replaces service checks.

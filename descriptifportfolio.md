# CineAgent — AI Alternate Film Endings

## Tagline
Multi-agent AI platform that generates creative alternate film endings using LangGraph orchestration.

## Description
A full-stack web application where users enter a film title and receive AI-generated alternate endings in multiple creative modes (Butterfly Effect, Genre Swap, Director's Cut). Powered by a LangGraph multi-agent pipeline with specialized agents for context enrichment, story analysis, creative writing, critique, and formatting. Features streaming output via Server-Sent Events.

## Motivation
Showcasing advanced multi-agent orchestration with LangGraph — each agent has a specialized role in the creative pipeline, demonstrating how complex AI workflows can produce high-quality narrative content.

## Tech Stack
- **Backend**: Python 3.11+, FastAPI, LangGraph, Celery, Redis
- **Database**: PostgreSQL, SQLAlchemy (async)
- **AI/ML**: LangGraph multi-agent pipeline, Tavily (web search)
- **Frontend**: Next.js 14+ (App Router), Tailwind CSS, shadcn/ui, Zustand
- **Streaming**: Server-Sent Events (SSE)

## Key Features
- Multi-agent LangGraph pipeline (enrichment → analysis → writing → critique → formatting)
- Tavily web search for real-time film context enrichment
- Streaming generation output via Server-Sent Events
- Immutable state pattern with TypedDict for agent coordination
- Repository pattern for all database access

## Skills Demonstrated
- LangGraph multi-agent orchestration
- Advanced prompt engineering for creative writing
- Real-time streaming architectures (SSE)
- Full-stack development (Next.js + FastAPI)
- Repository and immutable state patterns

## Category
`AI/ML` · `Full-Stack` · `Multi-Agent` · `Creative AI`

## Status
In Progress

## Complexity
⭐⭐⭐⭐⭐ Advanced

## Links
- GitHub: https://github.com/yanimohellebi26/cineAgent

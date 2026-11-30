# AI Game Master — Brief & World Summary

## Objective

Build a text-adventure game engine where a local LLM (via an OpenAI-compatible API) parses natural-language player commands into structured actions and narrates outcomes, while a **deterministic Python rule engine** remains the sole authority over game state, validation, and win/loss conditions.

## World Summary: *The Sunstone of Virelia Manor*

- **8 Rooms:** `courtyard` (start), `foyer`, `garden`, `greenhouse`, `market_stall`, `library`, `cellar` (dark hazard), `observatory` (win location).
- **12 Items:** `lantern`, `old_journal`, `silver_brooch`, `healing_herb`, `iron_key`, `oil_flask`, `ancient_tome`, `crystal_lens`, `sunstone_amulet`, `brass_key`, `rope`, `health_potion`.
- **2 Locked Doors (from `foyer`):**
  - North to `library` (requires `iron_key`, found in `greenhouse`).
  - West to `cellar` (requires `brass_key`, bought from `mara` in `market_stall`).
- **1 Shopkeeper:** `mara` (Mara the Tinkerer) in `market_stall`, selling `brass_key` (15), `rope` (10), and `health_potion` (12), and buying scavenged relics.
- **Win Condition:** Obtain `sunstone_amulet` from the dark `cellar` (requires lighting `lantern` first to avoid sulfur-pit damage) and `use sunstone_amulet` in `observatory`.
- **Loss Condition:** Health reaches `0` (e.g., stumbling repeatedly in the dark `cellar`).

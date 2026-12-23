# Building AI Studio — Master architecture viewer

**Frozen design reference, not an implementation or acceptance report.** These visual companions preserve the original [MASTER-V8.4.3.mmd](MASTER-V8.4.3.mmd), rather than replacing it. They avoid GitHub's Mermaid maximum text size limitation.

| View | How to use |
|---|---|
| [Complete SVG map](MASTER-V8.4.3-MAP.svg) | Open the GitHub image preview or use Download raw file and open the SVG in your browser. Zoom in to read node IDs and titles; hover for their full text and connection labels. |
| [Interactive HTML viewer](MASTER-V8.4.3-VIEWER.html) | Click **Download raw file** on GitHub, then open the downloaded HTML in Chrome or Firefox. No installation, server, login or network is required for the downloaded viewer. Search technical text, select groups, zoom and pan, inspect relationships, and view/download the complete Mermaid source. GitHub does not execute HTML files in its repository file preview. |
| [Original Mermaid source](MASTER-V8.4.3.mmd) | Select the Code tab to read the original. |
| [Execution overview](EXECUTION-OVERVIEW.mmd) | Small Mermaid diagram for a high-level view. |

## Source and coverage

- Source Git blob: `97ee9851f838b3d50080374879b90e03b84b78b1` (194,033 UTF-8 bytes, 2,658 lines).
- SHA-256: `4a6666846e3fcab5ba63dd33f5721cdf7b8bc2375352cd0de4ff678b899a1ad4`.
- Parsed coverage: 600 named nodes, 69 groups, 1,012 connections after expanding chained arrows. All endpoints resolve; zero duplicate IDs or unparsed graph statements.
- The SVG layout is a generated grouped map, not a byte-identical Mermaid rendering. It retains all edges, their direction/style and label tooltips; long titles are abbreviated on the card, with complete text in the SVG title and HTML details. The HTML embeds the full original Mermaid text and the SVG.
- Checks: parsed SVG XML, counted all 600 nodes and 1,012 edges in the HTML, checked JavaScript syntax with Node. Interactive browser execution has not been verified in this environment.
- No changes to the master reference, architectural contracts, or product runtime.

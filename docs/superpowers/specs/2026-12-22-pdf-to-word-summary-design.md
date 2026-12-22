# A PDF in, a Word summary out

Approved by the user on 22 December 2026. Separate from question answering.

## What the user gets

A "Summarise" page. Drop in any PDF with selectable text, see its page count and the estimated cost, press "Make my summary", download a real `.docx` of one or two pages: a short overview, key facts, main points with page numbers, things to watch, and what the document leaves unclear.

## Approaches

| Option | Trade-off | Decision |
|-|-|-|
| One model call over the whole document | Sees everything at once, so it can weigh what matters. Cost grows with length. | **Chosen** |
| Summarise parts, then combine | Handles any length, but more calls, and links between distant parts are lost | Not needed under 200 pages |
| Fill the 7 register fields | Exact, but only works for contracts | No: the user wants any PDF |

## Rules

- **Any PDF, so pages and not clauses.** The clause parser needs a contract. A summary uses the same text extraction, page by page.
- **The model quotes, code checks.** Every fact and point carries a verbatim quote. Code looks the quote up in the page text, takes the page number from where it is found, and checks that every number in the point is in the quote. A point that fails is left out, and the Word file says how many were.
- **The overview and the unclear list have no quote.** They describe the whole document, so only their numbers are checked, against the whole text. The Word file says this.
- **No checked point at all is an error,** not an empty document.
- **Money.** The estimate is shown before anything is spent. A document estimated above $0.25 is refused. The call goes through `MeteredProvider` and the existing ledger.
- **Privacy.** The PDF is read in memory and a temporary file, then deleted. It does not join the contract list. No text in logs. The page says that the text goes to OpenAI.
- **Upload checks** are the existing ones (20 MB, 200 pages, text layer, no password) without the "is this a contract?" check.

## Parts

- `summary/document.py`: PDF bytes to page texts.
- `summary/summariser.py`: estimate, the model call, and the checks. Prompt in `summary/prompts/summary_v1.md`.
- `summary/word.py`: a checked summary to `.docx` bytes with `python-docx`.
- `api/summaries.py`: `POST /summaries/estimate` and `POST /summaries`.
- `experiments/configs/S1.yaml`: model, prices and the cost limit for one document.
- `web/src/components/SummaryPage.tsx`.

## Not included

No accuracy score: there is no gold set for summaries. The checks show that a point is in the document, not that it is the most important one.

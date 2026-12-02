"""Write the Quarto research page (index.qmd) from the shared research narrative.

Run from the repository root:

    python scripts/build_quarto_page.py
    quarto preview                 # local check
    quarto publish gh-pages        # publish to GitHub Pages

The narrative, captions and references come from scripts/publication_content.py,
so the website, Word report and Markdown report stay consistent. The rendered site
is written to _site/ (not committed) and published from the gh-pages branch.
"""
from pathlib import Path
from html import escape
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from publication_content import ROOT, content  # noqa: E402

D = content()
REPO = D['repository']
SITE = D['website']
INCLUDES = ROOT / '_includes'
TABLE_CAPTIONS = {4: ('Annual larger-grocery authorization and access context', 'tbl-annual'),
                  6: ('Event access comparisons from the same tract origins', 'tbl-events')}


def cite(text):
    """Turn numbered citations such as [1–4] or [5, 9] into links to the reference list."""
    def link(number):
        return f'[{number}](#ref-{number}){{.cite}}'

    def replace(match):
        parts = []
        for token in match.group(1).split(','):
            token = token.strip()
            if '–' in token:
                start, end = token.split('–')
                parts.append(f'{link(start)}–{link(end)}')
            else:
                parts.append(link(token))
        return '\\[' + ', '.join(parts) + '\\]'
    return re.sub(r'\[(\d+(?:\s*[,–]\s*\d+)*)\]', replace, text)


def strip_label(caption):
    return re.sub(r'^Figure \d+\.\s*', '', caption)


def block(b):
    if 'paragraph' in b:
        return cite(b['paragraph'])
    if 'figure' in b:
        name = b['figure']
        caption = cite(strip_label(b['caption']))
        alt = b['caption'].replace('"', "'")
        return (f'![{caption} [Download SVG](outputs/figures/{name}.svg)](outputs/figures/{name}.png)'
                f'{{#fig-{name.split("_", 1)[1].replace("_", "-")} fig-alt="{alt}" .column-body-outset}}')
    t = b['table']
    caption, identifier = TABLE_CAPTIONS[len(t['headers'])]
    rows = ['| ' + ' | '.join(t['headers']) + ' |', '|' + '|'.join([':---'] + ['---:'] * (len(t['headers']) - 1)) + '|']
    rows += ['| ' + ' | '.join(row) + ' |' for row in t['rows']]
    return '\n'.join(rows) + f'\n\n: {caption} {{#{identifier} .striped}}'


def event_explorer():
    events = json.loads((ROOT / 'site/event_maps.json').read_text())
    options = ''.join(f'<option value="{e["id"]}"{" selected" if e["id"] == "walmart_kenwood" else ""}>'
                      f'{escape(e["label"])} — {e["type"]}</option>' for e in events)
    html = f'''<div class="event-explorer" id="event-explorer">
<h3>One event, the same neighborhoods</h3>
<p>Compare modeled one-way walking minutes to the nearest eligible larger grocery outlet. Both panels use the same origins, street network and scale.</p>
<label for="event-select">Choose a business event</label>
<select id="event-select">{options}</select>
<div class="event-stats"><div><span>Before</span><strong id="event-before">11.48 min</strong></div><div><span>After</span><strong id="event-after">16.10 min</strong></div><div><span>Change</span><strong id="event-change">+4.62 min</strong></div></div>
<a id="map-full" href="outputs/figures/explorer/walmart_kenwood.png"><img id="event-map" src="outputs/figures/explorer/walmart_kenwood.png" alt="Kenwood before and after tract access maps"></a>
<p class="mini" id="map-summary" aria-live="polite">Kenwood: 22 tract origins. Population-weighted modeled walking time increases from 11.48 to 16.10 minutes.</p>
<p class="mini"><a id="map-svg" href="outputs/figures/explorer/walmart_kenwood.svg">Download this figure as SVG</a></p>
<details><summary>View tract values</summary><table><thead><tr><th>Tract GEOID</th><th>Before minutes</th><th>After minutes</th></tr></thead><tbody id="tract-values"></tbody></table></details>
<noscript><p>The selector requires JavaScript. Kenwood is shown above; all six events appear in the figures and downloadable data.</p></noscript>
</div>'''
    script = '''(()=>{const events=EVENT_DATA;const select=document.getElementById('event-select');
const fmt=v=>(v>0?'+':'')+v.toFixed(2)+' min';
function draw(){const e=events.find(x=>x.id===select.value);if(!e)return;
const img=document.getElementById('event-map');img.src=e.png;img.alt=e.label+': before and after tract access';
document.getElementById('map-full').href=e.png;document.getElementById('map-svg').href=e.svg;
document.getElementById('event-before').textContent=e.before.toFixed(2)+' min';
document.getElementById('event-after').textContent=e.after.toFixed(2)+' min';
document.getElementById('event-change').textContent=fmt(e.change);
const direction=e.change>0?'longer':e.change<0?'shorter':'unchanged';
document.getElementById('map-summary').textContent=`${e.label}: ${e.n} tract origins. Population-weighted modeled walking time: ${e.before.toFixed(2)} minutes before and ${e.after.toFixed(2)} minutes after (${Math.abs(e.change).toFixed(2)} minutes ${direction}). Modeled access, not observed journeys.`;
document.getElementById('tract-values').replaceChildren(...e.tracts.map(t=>{const row=document.createElement('tr');
[t.geoid,t.walk_before_minutes.toFixed(2),t.walk_after_minutes.toFixed(2)].forEach(v=>{const c=document.createElement('td');c.textContent=v;row.append(c);});return row;}));}
select.addEventListener('change',draw);draw();})();'''.replace('EVENT_DATA', json.dumps(events).replace('</', '<\\/'))
    INCLUDES.mkdir(exist_ok=True)
    (INCLUDES / 'event_explorer.md').write_text('```{=html}\n' + html + '\n<script>\n' + script + '\n</script>\n```\n')
    return '{{< include _includes/event_explorer.md >}}'


def yaml_block(text, indent=2):
    return '\n'.join(' ' * indent + line for line in text.splitlines())


def main():
    pages = D['pages']
    abstract = next(p for p in pages if p['id'] == 'abstract')
    abstract_text = '\n\n'.join(b['paragraph'] for b in abstract['blocks'])
    summary = {e['event_id']: e for e in json.loads((ROOT / 'data/processed/analysis_summary.json').read_text())['events']}
    kenwood, englewood = summary['walmart_kenwood'], summary['save_a_lot_englewood']

    body = []
    for page in pages:
        if page['id'] == 'abstract':
            continue
        parts = [f'## {page["title"]} {{#{page["id"]}}}'] + [block(b) for b in page['blocks']]
        if page['id'] == 'results':
            parts.append(event_explorer())
        body.append('\n\n'.join(parts))

    front = f'''---
title: "Grocery Closures and Neighborhood Access in Chicago"
subtitle: "{D['subtitle']}"
author:
  - name:
      given: "Emmanuel Amissah"
      family: "Sampson"
    affiliations:
      - name: "Stuart Weitzman School of Design, University of Pennsylvania"
date: 2026-11-17
date-format: "D MMMM YYYY"
abstract: |
{yaml_block(abstract_text)}
keywords:
  - grocery access
  - retail closures
  - SNAP retailers
  - network accessibility
  - Chicago
citation:
  type: report
  publisher: University of Pennsylvania
  version: "{D['version']}"
  url: {SITE}
google-scholar: true
---
'''
    highlights = f'''::: {{.highlights}}
::: {{}}
[6 events, 5 sites]{{.stat}}
[Five verified closures and one replacement opening, 2022–2023, within a 2021–2025 study window]{{.label}}
:::
::: {{}}
[+{kenwood['walk_change_minutes']:.2f} min]{{.stat}}
[Kenwood Walmart closure: {kenwood['walk_before_minutes']:.2f} → {kenwood['walk_after_minutes']:.2f} minutes across {kenwood['included_origins']} tract origins]{{.label}}
:::
::: {{}}
[−{abs(englewood['walk_change_minutes']):.2f} min]{{.stat}}
[Englewood Save A Lot opening: {englewood['walk_before_minutes']:.2f} → {englewood['walk_after_minutes']:.2f} minutes across {englewood['included_origins']} tract origins]{{.label}}
:::
:::

Population-weighted, modeled one-way walking time. Nearby alternatives determine the size of the access change; actual journeys and mode shifts remain unmeasured.
'''
    references = '\n'.join(f'<li id="ref-{n}">{escape(label)} <a href="{escape(url)}">Source</a></li>'
                           for n, label, url in D['references'])
    records = f'''## References {{#references .appendix .unnumbered}}

Numbers in the text refer to these sources. Data acquisition timestamps are retained in the source manifest.

```{{=html}}
<ol class="reference-list">
{references}
</ol>
```

## Research records and downloads {{#records .appendix .unnumbered}}

The Word and PDF reports share the same narrative and ten figures as this website. Six additional Matplotlib map pairs support the event explorer. Start with notebook 02 for the executed access comparisons.

::: {{.downloads}}
[**PDF report**[Formatted for reading and submission]{{}}](outputs/public/Chicago_Grocery_Access_Report.pdf)
[**Word report**[Editable academic report]{{}}](outputs/public/Chicago_Grocery_Access_Report.docx)
[**Reproducible release**[Code, notebooks, inputs and street graphs]{{}}]({REPO}/releases/tag/{D['version']})
:::

**Notebooks.** [Before and after access]({REPO}/blob/main/notebooks/02_before_after_access.ipynb) · [Historical evidence and date audit]({REPO}/blob/main/notebooks/01_historical_evidence.ipynb) · [Mobility audit and causal design]({REPO}/blob/main/notebooks/03_mobility_and_causal_design.ipynb)

**Methods and data.** [Research protocol]({REPO}/blob/main/docs/research_protocol.md) · [Data dictionary]({REPO}/blob/main/docs/data_dictionary.md) · [Verified business-event ledger]({REPO}/blob/main/data/processed/verified_events.csv) · [Tract-origin access comparisons]({REPO}/blob/main/data/processed/event_access_origins.csv)

**Provenance.** [Source records and checksums]({REPO}/blob/main/data/source_manifest.json) · [Street network provenance]({REPO}/blob/main/data/network_manifest.json) · [Data attribution and redistribution]({REPO}/blob/main/docs/data_licenses.md)

The {D['version']} research release includes public processed inputs, executed notebooks, source code and derived historical street graphs. Raw national files can be retrieved with the documented downloader. Licensed mobility source files are excluded; notebook 03 records the inputs still needed for observed mobility and causal estimates. Routes use © OpenStreetMap contributors, ODbL 1.0, via Geofabrik. Original code is MIT licensed; third-party data retain their own terms.

::: {{.notice-box}}
**City of Chicago data notice.** This site provides applications using data that has been modified for use from its original source, www.cityofchicago.org, the official website of the City of Chicago. The City of Chicago makes no claims as to the content, accuracy, timeliness, or completeness of any of the data provided at this site. The data provided at this site is subject to change at any time. It is understood that the data provided at this site is being used at one's own risk.
:::
'''
    (ROOT / 'index.qmd').write_text(front + '\n' + highlights + '\n' + '\n\n'.join(body) + '\n\n' + records)
    print('Wrote index.qmd and the event explorer include')


if __name__ == '__main__':
    main()

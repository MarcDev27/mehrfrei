#!/usr/bin/env python3
"""Builds the Gumroad bundle: product/out/Mehrfrei-Urlaubsplaner-<year>.zip (+ preview images for the website)."""
import asyncio, json, os, shutil, subprocess, zipfile
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
Y = json.load(open(os.path.join(HERE, 'data.json')))['year']
OUT = os.path.join(HERE, 'out')
NAME = f'Mehrfrei-Urlaubsplaner-{Y}'

GUIDE_SECTIONS = {
 'de': ("Deutsch", "<p><b>PDF/</b>: Jahresplaner zum Ausdrucken (A4 quer, druckt auch auf A3) für jedes {regions}. Seite 1: Jahreskalender mit Feiertagen{school} und Brückentag-Tipps. Seite 2: alle Feiertage, die besten Brückentage und Platz für deine Planung.</p><p><b>Excel/</b>: die Excel-Datei in Excel öffnen oder in Google Drive hochladen und mit Google Tabellen öffnen. Im Blatt „Start“ {region1} wählen, im „Kalender“ {code} eintragen. „Team“ zeigt Überschneidungen, „Familie“ Schulferientage ohne Betreuung.</p>"),
 'en': ("English", "<p><b>PDF/</b>: printable year planners (A4 landscape, also prints on A3) for every {regions_en}, with public holidays{school_en} and bridge-day tips, plus a page listing the best bridge days.</p><p><b>Excel/</b>: open the Excel file in Excel, or upload it to Google Drive and open it with Google Sheets. Pick your region on “Start”, then type L (leave) or H (half day) on “Calendar”. “Team” shows clashes, “Family” shows school-holiday days without cover.</p>"),
 'fr': ("Français", "<p><b>PDF/</b> : calendriers annuels à imprimer (A4 paysage, imprimables aussi en A3) pour chaque canton, avec jours fériés et ponts conseillés. <b>Excel/</b> : ouvrez le fichier Excel dans Excel ou Google Sheets, choisissez votre canton sur « Accueil », puis tapez C (congé) ou D (demi-journée) dans « Calendrier ».</p>"),
 'it': ("Italiano", "<p><b>PDF/</b>: calendari annuali da stampare (A4 orizzontale, stampabili anche in A3) per ogni cantone, con giorni festivi e ponti consigliati. <b>Excel/</b>: apri il file Excel in Excel o Google Sheets, scegli il tuo cantone in «Inizio» e scrivi F (ferie) o M (mezza giornata) in «Calendario».</p>"),
}
PACK = {  # folder name in ZIP, title, wording
 'at': dict(zipname='Oesterreich', title='Österreich', regions='Bundesland', regions_en='Austrian state', region1='dein Bundesland', code='U (Urlaubstag) oder H (halber Tag)', school=', Schulferien', school_en=', school holidays'),
 'de': dict(zipname='Deutschland', title='Deutschland', regions='Bundesland', regions_en='German state', region1='dein Bundesland', code='U (Urlaubstag) oder H (halber Tag)', school=', Schulferien', school_en=', school holidays'),
 'ch': dict(zipname='Schweiz', title='Schweiz · Suisse · Svizzera', regions='Kanton', regions_en='Swiss canton', region1='deinen Kanton', code='F (Ferientag) oder H (halber Tag)', school='', school_en=''),
}
COUNTRY_DIR = {'at': 'Austria', 'de': 'Germany', 'ch': 'Switzerland'}

def guide_html(cc, langs):
    p = PACK[cc]
    body = ''.join(f"<h2>{GUIDE_SECTIONS[l][0]}</h2>" + GUIDE_SECTIONS[l][1].format(**p) for l in langs)
    if cc == 'ch': body = body.replace('ß', 'ss')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 16mm; }} body {{ font-family: 'Helvetica Neue', Arial, sans-serif; color: #16243a; font-size: 9.5pt; line-height: 1.45; }}
h1 {{ font-size: 18pt; margin: 0 0 4mm; }} h2 {{ font-size: 11pt; margin: 6mm 0 1.5mm; border-bottom: 0.4mm solid #16243a; padding-bottom: 1mm; }}
p {{ margin: 0 0 1.5mm; }} .muted {{ color: #4a5a72; font-size: 8pt; }}
</style></head><body><h1>Mehrfrei · Urlaubsplaner {Y} · {p['title']}</h1>{body}
<h2>Lizenz · Licence</h2>
<p class="muted">Für den persönlichen Gebrauch und die Nutzung im eigenen Team oder Unternehmen. Weiterverkauf und Weitergabe der Dateien sind nicht erlaubt. · For personal use and use within your own team or company. Reselling or redistributing the files is not permitted.</p>
<p class="muted">Alle Termine sorgfältig mit amtlichen Quellen abgeglichen, aber ohne Gewähr. · Carefully checked against official sources, without guarantee. mehrfrei.net</p></body></html>"""

async def guide_pdf(html, path):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
        pg = await b.new_page(); await pg.set_content(html); await pg.pdf(path=path, format='A4', print_background=True); await b.close()

def main():
    data = json.load(open(os.path.join(HERE, 'data.json')))
    for country in data['countries']:
        cc, langs = country['code'], country['langs']
        name = f"{NAME}-{PACK[cc]['zipname']}"
        stage = os.path.join(OUT, 'packs', name)
        shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
        shutil.copytree(os.path.join(OUT, 'pdf', COUNTRY_DIR[cc]), os.path.join(stage, 'PDF'))
        shutil.copytree(os.path.join(OUT, 'excel', cc), os.path.join(stage, 'Excel'))
        asyncio.run(guide_pdf(guide_html(cc, langs), os.path.join(stage, 'START-HIER_START-HERE.pdf')))
        zpath = os.path.join(OUT, name + '.zip')
        with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(stage):
                for f in sorted(files):
                    full = os.path.join(root, f); z.write(full, os.path.relpath(full, os.path.join(OUT, 'packs')))
        print(zpath, round(os.path.getsize(zpath) / 1e6, 1), 'MB')
    prev = os.path.join(OUT, 'previews'); os.makedirs(prev, exist_ok=True)
    for lang, rel in {'de': 'Austria/Deutsch/Urlaubsplaner-{y}-wien.pdf', 'en': 'Germany/English/Leave-planner-{y}-bavaria.pdf',
                      'fr': 'Switzerland/Francais/Planificateur-conges-{y}-geneve.pdf', 'it': 'Switzerland/Italiano/Pianificatore-ferie-{y}-ticino.pdf'}.items():
        src = os.path.join(OUT, 'pdf', rel.format(y=Y))
        subprocess.run(['pdftoppm', '-r', '110', '-jpeg', '-jpegopt', 'quality=82', '-f', '1', '-l', '1', '-singlefile', src, os.path.join(prev, f'planner-{lang}')], check=True, stderr=subprocess.DEVNULL)

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""KAGE-LAB Academy: desktop mission tracker and learning journal.
No external Python dependencies. User data stays local.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tkinter as tk
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from uuid import uuid4

APP_DIR = Path.home() / '.local' / 'share' / 'kage-lab-academy'
DATA_FILE = APP_DIR / 'academy.json'
LEVELS = {'H0': 'Ohne Hilfe', 'H1': 'Kleiner Hinweis', 'H2': 'Schrittfolge', 'H3': 'Vorgemacht'}
APP_VERSION = '1.2'
MISSIONS = [
    ('RTJ-001', 'Terminal selbst bedienen', 'Linux', 'i9', 'Terminal öffnen; pwd, ls und cd in eigenen Worten erklären.', 10),
    ('RTJ-002', 'Eigenen Übungsordner anlegen', 'Linux', 'i9', 'Mit mkdir einen Ordner anlegen und mit ls und cat den Inhalt prüfen.', 10),
    ('RTJ-003', 'Unsere Geräte im Netz', 'Netzwerk', 'i9 + Dagobert', 'Eigene IP, Gateway und Schnittstelle ablesen und als Skizze erklären.', 15),
    ('RTJ-004', 'Anfrage und Antwort sichtbar machen', 'Netzwerk', 'i9', 'Eigene Testkommunikation in Wireshark beobachten und beschreiben.', 20),
    ('RTJ-005', 'Kali-Labor prüfen', 'Pentesting', 'i9 + Kali VM', 'Isolation, Labor-IP und zulässige Ziele verifizieren; noch kein Scan.', 20),
    ('RTJ-006', 'HTTP im Juice Shop', 'Pentesting', 'Kali + Juice Shop', 'Eine Browseranfrage und ihre Antwort im eigenen Labor erklären.', 20),
    ('RTJ-007', 'Port und Dienst', 'Pentesting', 'Kali + Testziel', 'Nur ein bestätigtes, freigegebenes Laborziel begrenzt prüfen.', 25),
    ('RTJ-008', 'Ereignis in Wazuh', 'Blue Team', 'i9 + Testsystem', 'Einen erlaubten Testeintrag und sein Ergebnis zuordnen.', 25),
    ('RTJ-009', 'Widerstand messen', 'Elektronik', 'Multimeter', 'Einen stromlosen Widerstand messen und Ohm verstehen.', 15),
    ('RTJ-010', 'LED mit Vorwiderstand', 'Elektronik', 'Breadboard', 'Sichere Kleinspannungs-Schaltung bauen und dokumentieren.', 20),
    ('RTJ-011', 'Erste SMD-Lötstelle', 'SMD', 'Übungsplatine', 'Lötstelle unter Mikroskop prüfen und dokumentieren.', 25),
    ('RTJ-012', 'Mein erstes Python-Tool', 'Programmierung', 'i9', 'Ein selbst getipptes, getestetes Skript mit Variablen.', 25),
    ('RTJ-013', 'Flipper IR auf eigenem Gerät', 'Flipper', 'Flipper Zero', 'Ein eigenes IR-Gerät kontrolliert testen.', 15),
    ('RTJ-014', 'ESP32-Ampel', 'Mikrocontroller', 'ESP32/Arduino', 'LED-Folge mit sicherer Pinbelegung aufbauen.', 25),
    ('RTJ-015', 'Smartphone-Fehlerdiagnose', 'Reparatur', 'iPhone X/12', 'Stromloses Gerät visuell prüfen und Fehlerhypothese dokumentieren.', 25),
    ('RTJ-016', 'Eigenes 3D-Teil', 'CAD/3D', 'Makerspace', 'Halterung maßnehmen, konstruieren und Passung prüfen.', 25),
    ('RTJ-017', 'USB-Systembericht selbst erstellen', 'Flipper/Windows', 'Dagobert + Flipper', 'Manuell verstandene Abfragen lokal als DuckyScript testen und erklären.', 25),
    ('RTJ-018', 'Linux-Transferaufgabe', 'Linux', 'i9 / Bandit', 'Eine neue Datei-/Suchaufgabe lösen und bekannte Befehle eigenständig übertragen.', 15),
    ('RTJ-019', 'CSV-Filter mit Fehlerbehandlung', 'Python', 'i9', 'Eigene Test-CSV filtern; offene Aufgaben zählen; fehlende Datei behandeln.', 25),
]

def blank():
    return {'schema': 1, 'progress': {}, 'journal': [], 'history': [], 'review': {}, 'legacy_import': []}

def load(path: Path = DATA_FILE):
    if not path.exists():
        return blank()
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict) or obj.get('schema') != 1:
        raise ValueError('Unbekanntes oder beschädigtes Datenformat')
    for k, v in blank().items():
        obj.setdefault(k, v)
    return obj

def save(data, path: Path = DATA_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Maintain a last-known-good copy before each replace.
    if path.exists():
        shutil.copy2(path, path.with_suffix('.json.bak'))
    tmp = path.with_name(path.name + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)

def earned_xp(data):
    # Rewards for VERIFIED practical completion. No passive checkboxes.
    values = {m[0]: m[5] for m in MISSIONS}
    return sum(values.get(mid, 0) for mid, p in data['progress'].items() if p.get('status') == 'bestanden')

def record_result(data, mission_id: str, note: str, evidence: str, help_level: str, explained: bool, passed: bool):
    if mission_id not in {m[0] for m in MISSIONS}:
        raise ValueError('Mission nicht gefunden')
    if help_level not in LEVELS:
        raise ValueError('Hilfegrad fehlt')
    if not note.strip():
        raise ValueError('Schreibe deine Beobachtung auf.')
    if passed and (not explained or not evidence.strip()):
        raise ValueError('Bestanden erfordert Erklärung und Ergebnisnachweis.')
    if passed and not Path(evidence).expanduser().is_file():
        raise ValueError('Der angegebene Nachweis muss eine existierende Datei sein.')
    today = date.today().isoformat()
    before = data['progress'].get(mission_id, {})
    status = 'bestanden' if passed or before.get('status') == 'bestanden' else 'in Arbeit'
    data['progress'][mission_id] = {'status': status, 'help': help_level, 'note': note.strip(), 'evidence': evidence.strip(), 'explained': bool(explained), 'updated': today}
    if before.get('status') == 'bestanden' and not passed:
        data['progress'][mission_id] = before
    data['history'].append({'time': datetime.now().isoformat(timespec='seconds'), 'mission': mission_id, 'status': status, 'help': help_level})
    if before.get('status') == 'bestanden' and not passed:
        add_journal(data, mission_id, note, '', 'Wiederholung fortsetzen', help_level, evidence)
    if passed and before.get('status') != 'bestanden':
        data['review'][mission_id] = {'repeats_done': [], 'next_days': [1, 3, 7, 14], 'completed_on': today}
    return status

def add_journal(data, mission, observed, understood, next_step, help_level, evidence=''):
    if not observed.strip():
        raise ValueError('Eine eigene Beobachtung fehlt.')
    if help_level not in LEVELS:
        raise ValueError('Hilfegrad fehlt')
    data['journal'].append({'id': uuid4().hex[:12], 'date': datetime.now().isoformat(timespec='minutes'), 'mission': mission,
      'observed': observed.strip(), 'understood': understood.strip(), 'next_step': next_step.strip(), 'help': help_level,
      'evidence': evidence.strip()})

def import_legacy(data, source: Path, kind: str):
    source = source.expanduser().resolve()
    if not source.is_file():
        raise ValueError('Datei nicht gefunden')
    if source.stat().st_size > 5_000_000:
        raise ValueError('Datei zu groß')
    obj = json.loads(source.read_text(encoding='utf-8'))
    if kind == 'journal':
        if not isinstance(obj, list):
            raise ValueError('Altes Journal muss eine Liste sein')
    elif kind == 'mission':
        if not isinstance(obj, dict) or not {'xp', 'history'} <= obj.keys():
            raise ValueError('Ungültige Missionendatei')
    else:
        raise ValueError('Unbekannter Dateityp')
    digest = str(source) + ':' + kind
    if digest in data['legacy_import']:
        raise ValueError('Diese Datei wurde bereits importiert')
    # Import snapshots preserved as historic reference, never rewrite them as verified academy progress.
    data.setdefault('legacy_snapshots', []).append({'kind': kind, 'source': str(source), 'imported': date.today().isoformat(), 'data': obj})
    data['legacy_import'].append(digest)
    return len(obj) if isinstance(obj, list) else len(obj.get('history', []))

EXCHANGE_FORMAT = 'kage_lab_exchange_v1'

def export_chat_report(data):
    """Human-readable status to paste into the pinned chat; no private file paths."""
    lines = ['RED TEAM JUNKIE – Lernstand für ChatGPT',
             'Dies ist der Stand aus meiner lokalen Academy-App, bitte für die nächste Übung verwenden.',
             f'Missionen: {sum(p.get("status") == "bestanden" for p in data["progress"].values())}/{len(MISSIONS)}; XP: {earned_xp(data)}; Journal: {len(data["journal"])}',
             'Missionen (nur mit Fortschritt):']
    for mid, entry in sorted(data['progress'].items()):
        if mid in {m[0] for m in MISSIONS}:
            lines.append(f'- {mid}: {entry.get("status", "offen")}; Hilfe {entry.get("help", "?")}; Beobachtung {entry.get("note", "")[:180]}')
    lines.append('Letzte drei Lernnotizen:')
    for j in data['journal'][-3:]:
        lines.append(f'- {j.get("mission", "")}: {j.get("observed", "")[:180]} / Verstanden: {j.get("understood", "")[:160]} / Hilfe: {j.get("help", "?")}')
    lines.append('Bitte nach unserer Übung Lernjournal-Einträge als JSON im Schema kage_lab_exchange_v1 bereitstellen, nur mit meiner bestätigten Beobachtung.')
    return '\n'.join(lines)

def import_chat_exchange(data, raw):
    """Import explicit journal notes; no commands, level changes, or XP from pasted text."""
    if not isinstance(raw, str) or len(raw) > 200_000:
        raise ValueError('Ungültiger oder zu großer Text.')
    text = raw.strip()
    if text.startswith('```'):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == '```':
            text = '\n'.join(lines[1:-1])
    exchange = json.loads(text)
    if not isinstance(exchange, dict) or exchange.get('format') != EXCHANGE_FORMAT:
        raise ValueError('Kein gültiger KAGE-LAB-ChatGPT-Austausch. Format: kage_lab_exchange_v1.')
    entries = exchange.get('journal_entries')
    if not isinstance(entries, list) or not 1 <= len(entries) <= 20:
        raise ValueError('Erwartet 1–20 Journaleinträge.')
    known = {j.get('source_id') for j in data['journal'] if j.get('source_id')}
    add = []
    valid_missions = {m[0] for m in MISSIONS}
    for item in entries:
        if not isinstance(item, dict): raise ValueError('Ungültiger Eintrag.')
        mid = item.get('mission', '')
        if mid not in valid_missions: raise ValueError(f'Unbekannte Mission: {mid!r}')
        sid = item.get('source_id', '')
        if not isinstance(sid, str) or not (4 <= len(sid) <= 120):
            raise ValueError('Jedem Eintrag muss eine eindeutige source_id zugeordnet sein.')
        if sid in known: continue
        def field(key, maxlen=1000):
            value = item.get(key, '')
            if not isinstance(value, str) or len(value) > maxlen: raise ValueError(f'Ungültiges Feld: {key}')
            return value.strip()
        observed = field('observed')
        understood = field('understood')
        next_step = field('next_step')
        help_level = field('help', 2)
        if not observed: raise ValueError('Eine eigene Beobachtung fehlt.')
        if help_level not in LEVELS: raise ValueError('Hilfegrad muss H0–H3 sein.')
        add.append({'id': uuid4().hex[:12], 'source_id': sid, 'date': datetime.now().isoformat(timespec='minutes'),
                    'mission': mid, 'observed': observed, 'understood': understood,
                    'next_step': next_step, 'help': help_level, 'evidence': ''})
        known.add(sid)
    data['journal'].extend(add)
    return len(add)


def portfolio_report(data):
    """Allowlist-only export. Never serialize user text, evidence or legacy snapshots."""
    lines = ['# RED TEAM JUNKIE – Lernportfolio', '', 'Selbst dokumentierte praktische Nachweise; keine externe Zertifizierung.', '', '| Mission | Ergebnis | Hilfe |', '| --- | --- | --- |']
    for mid, title, *_ in MISSIONS:
        item = data['progress'].get(mid, {})
        if item.get('status') == 'bestanden':
            help_level = item.get('help') if item.get('help') in LEVELS else 'unbekannt'
            lines.append(f'| {mid}: {title} | nachgewiesen | {help_level} |')
    if len(lines) == 6:
        lines.append('Noch keine nachgewiesenen Missionen.')
    return '\n'.join(lines) + '\n'

class Academy(tk.Tk):
    def __init__(self, initial_tab='missions'):
        super().__init__()
        self.title('RED TEAM JUNKIE – KAGE-LAB Academy 1.2')
        self.geometry('1040x760')
        self.minsize(800, 580)
        self.data = load()
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill='both', expand=True, padx=12, pady=10)
        self.mission_tab = ttk.Frame(self.tabs, padding=12)
        self.journal_tab = ttk.Frame(self.tabs, padding=12)
        self.progress_tab = ttk.Frame(self.tabs, padding=12)
        self.bridge_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.mission_tab, text='🎯 Missionen')
        self.tabs.add(self.journal_tab, text='📓 Lernjournal')
        self.tabs.add(self.progress_tab, text='📊 Fortschritt & Daten')
        self.tabs.add(self.bridge_tab, text='🔗 ChatGPT-Verbindung')
        self.setup_missions()
        self.setup_journal()
        self.setup_progress()
        self.setup_bridge()
        self.setup_plan()
        self.refresh()
        if initial_tab == 'journal':
            self.tabs.select(self.journal_tab)
        elif initial_tab == 'bridge':
            self.tabs.select(self.bridge_tab)

    def setup_plan(self):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text='🗓 Lernplan & GitHub')
        ttk.Label(tab, text='Ein Jahresplan, sechs aktive Tage, kein Nachholzwang.', font=('Sans', 12, 'bold')).pack(anchor='w')
        view = tk.Text(tab, wrap='word')
        view.pack(fill='both', expand=True, pady=8)
        plan = Path(__file__).with_name('LERNPLAN.md')
        self.set_text(view, plan.read_text(encoding='utf-8') if plan.exists() else 'LERNPLAN.md fehlt – Update vollständig installieren.')
        buttons = ttk.Frame(tab)
        buttons.pack(fill='x')
        ttk.Button(buttons, text='Portfolio-Vorschau / Export', command=self.export_portfolio).pack(side='left', padx=4)
        ttk.Button(buttons, text='GitHub-Portfolio öffnen', command=self.open_github).pack(side='left', padx=4)
        ttk.Label(tab, text='Bewusster Export statt automatischem Upload. Private Journaltexte bleiben lokal.').pack(anchor='w', pady=8)

    def open_github(self):
        import webbrowser
        webbrowser.open('https://github.com/SeA7K/python-projects')

    def export_portfolio(self):
        report = portfolio_report(self.data)
        window = tk.Toplevel(self)
        window.title('GitHub-Portfolio prüfen')
        window.geometry('800x500')
        view = tk.Text(window, wrap='word')
        view.pack(fill='both', expand=True)
        self.set_text(view, report)
        def write():
            target = filedialog.asksaveasfilename(parent=window, title='Geprüftes Portfolio speichern', initialfile='LERNPORTFOLIO.md', defaultextension='.md')
            if target:
                try:
                    Path(target).write_text(report, encoding='utf-8')
                    messagebox.showinfo('Exportiert', 'Markdown gespeichert. Nur diese geprüfte Datei bewusst auf GitHub hochladen.', parent=window)
                except OSError as e:
                    messagebox.showerror('Export fehlgeschlagen', str(e), parent=window)
        ttk.Button(window, text='Geprüfte Vorschau als Markdown speichern', command=write).pack(pady=8)

    def line(self, parent, label, row, value='', width=95):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky='nw', pady=6, padx=5)
        var = tk.StringVar(value=value)
        entry = ttk.Entry(parent, textvariable=var, width=width)
        entry.grid(row=row, column=1, sticky='ew', pady=6, padx=5)
        parent.columnconfigure(1, weight=1)
        return var

    def setup_missions(self):
        t=self.mission_tab
        ttk.Label(t, text='Eine Mission wählen → selbst durchführen → Ergebnis dokumentieren', font=('Sans', 12, 'bold')).pack(anchor='w', pady=(0, 8))
        cols=('id','title','category','status')
        self.tree=ttk.Treeview(t, columns=cols, show='headings', height=12, selectmode='browse')
        for key, label, width in [('id','ID',95),('title','Mission',370),('category','Bereich',160),('status','Stand',160)]:
            self.tree.heading(key,text=label);self.tree.column(key,width=width,anchor='w')
        self.tree.pack(fill='both',expand=True)
        self.tree.bind('<<TreeviewSelect>>',self.pick_mission)
        self.details=tk.StringVar()
        ttk.Label(t,textvariable=self.details,wraplength=940).pack(anchor='w',pady=8)
        result=ttk.LabelFrame(t,text='Mein Ergebnis',padding=10)
        result.pack(fill='x')
        self.note=self.line(result,'Was habe ich selbst beobachtet?',0)
        self.evidence=self.line(result,'Nachweisdatei (Foto / Screenshot / Code)',1)
        ttk.Button(result,text='Datei wählen',command=lambda:self.choose_file(self.evidence)).grid(row=1,column=2,padx=5)
        ttk.Label(result,text='Hilfestufe').grid(row=2,column=0,sticky='w',padx=5)
        self.help=tk.StringVar(value='H2')
        ttk.Combobox(result,textvariable=self.help,values=list(LEVELS),state='readonly',width=9).grid(row=2,column=1,sticky='w',padx=5)
        self.explained=tk.BooleanVar(value=False)
        ttk.Checkbutton(result,text='Ich kann den Vorgang in eigenen Worten erklären',variable=self.explained).grid(row=3,column=1,sticky='w',padx=5,pady=4)
        buttons=ttk.Frame(result);buttons.grid(row=4,column=1,sticky='w',pady=8)
        ttk.Button(buttons,text='Zwischenstand speichern',command=lambda:self.store_mission(False)).pack(side='left',padx=(0,8))
        ttk.Button(buttons,text='Als nachgewiesen markieren',command=lambda:self.store_mission(True)).pack(side='left')
        ttk.Label(t,text='Hinweis: „nachgewiesen“ = Datei + eigene Erklärung. Selbstständigkeit H0–H3 wird separat festgehalten.').pack(anchor='w',pady=8)

    def setup_journal(self):
        t=self.journal_tab
        ttk.Label(t,text='Kurzes Lernjournal – deine eigenen Worte, keine Aufsätze',font=('Sans',12,'bold')).pack(anchor='w',pady=10)
        form=ttk.Frame(t);form.pack(fill='x')
        self.jmid=self.line(form,'Mission (z.B. RTJ-001)',0)
        self.observed=self.line(form,'Was habe ich gesehen / gebaut?',1)
        self.understood=self.line(form,'Was habe ich verstanden?',2)
        self.next_step=self.line(form,'Was probiere ich als Nächstes?',3)
        self.j_evidence=self.line(form,'Bild / Datei (optional)',4)
        ttk.Button(form,text='Datei wählen',command=lambda:self.choose_file(self.j_evidence)).grid(row=4,column=2,padx=5)
        self.jhelp=tk.StringVar(value='H2')
        ttk.Label(form,text='Meine Hilfestufe').grid(row=5,column=0,sticky='w',padx=5)
        ttk.Combobox(form,textvariable=self.jhelp,values=list(LEVELS),state='readonly',width=10).grid(row=5,column=1,sticky='w',padx=5)
        ttk.Button(form,text='Journal-Eintrag speichern',command=self.store_journal).grid(row=6,column=1,sticky='w',pady=12)
        ttk.Label(t,text='Bisherige Einträge',font=('Sans',11,'bold')).pack(anchor='w',pady=(8,4))
        self.journal_list=tk.Text(t,height=13,wrap='word',state='disabled')
        self.journal_list.pack(fill='both',expand=True)

    def setup_progress(self):
        t=self.progress_tab
        self.stats=tk.StringVar()
        ttk.Label(t,textvariable=self.stats,font=('Sans',13,'bold')).pack(anchor='w',pady=10)
        ttk.Label(t,text='H0 = selbst | H1 = kleiner Hinweis | H2 = Schrittfolge | H3 = vorgemacht').pack(anchor='w')
        self.report=tk.Text(t,wrap='word',state='disabled',height=19)
        self.report.pack(fill='both',expand=True,pady=12)
        actions=ttk.Frame(t);actions.pack(anchor='w')
        ttk.Button(actions,text='Backup erstellen',command=self.backup).pack(side='left',padx=4)
        ttk.Button(actions,text='Altes Journal importieren',command=lambda:self.legacy('journal')).pack(side='left',padx=4)
        ttk.Button(actions,text='Alte Missionen importieren',command=lambda:self.legacy('mission')).pack(side='left',padx=4)
        ttk.Button(actions,text='Datenordner öffnen',command=self.open_folder).pack(side='left',padx=4)
        ttk.Label(t,text=f'Daten bleiben lokal: {DATA_FILE}',wraplength=920).pack(anchor='w',pady=8)

    def setup_bridge(self):
        t = self.bridge_tab
        ttk.Label(t, text='ChatGPT ↔ KAGE-LAB Academy', font=('Sans', 14, 'bold')).pack(anchor='w', pady=(0, 10))
        ttk.Label(t, text=(
            'Dies ist eine kontrollierte Übergabe, kein Direktzugriff auf deinen angehefteten Chat. '
            'Einträge aus ChatGPT werden als Lernjournal-Notizen importiert; XP und bestandene Missionen '
            'bleiben unverändert.'), wraplength=900).pack(anchor='w', pady=(0, 12))
        buttons = ttk.Frame(t)
        buttons.pack(fill='x', pady=(0, 8))
        ttk.Button(buttons, text='📋 Lernstand für ChatGPT kopieren', command=self.copy_report).pack(side='left', padx=4)
        ttk.Button(buttons, text='📥 Aus Zwischenablage übernehmen', command=self.import_clipboard).pack(side='left', padx=4)
        ttk.Button(buttons, text='📂 ChatGPT-JSON-Datei importieren', command=self.import_exchange_file).pack(side='left', padx=4)
        ttk.Label(t, text='Format: kage_lab_exchange_v1 – ausschließlich Lernjournal, keine versteckten Befehle.').pack(anchor='w', pady=5)
        ttk.Label(t, text='So funktioniert es: Hier Lernstand kopieren → in den angehefteten Chat einfügen → nach der Übung JSON-Austauschdatei übernehmen.', wraplength=900).pack(anchor='w', pady=5)
        self.bridge_preview = tk.Text(t, wrap='word', height=16)
        self.bridge_preview.pack(fill='both', expand=True, pady=10)
        self.bridge_preview.insert('1.0', 'Unser ChatGPT-Austauschfeld.\n\nDie Daten bleiben lokal, bis du sie bewusst kopierst.\n')

    def copy_report(self):
        report = export_chat_report(self.data)
        self.clipboard_clear()
        self.clipboard_append(report)
        self.update()
        self.bridge_preview.delete('1.0', tk.END)
        self.bridge_preview.insert('1.0', report)
        messagebox.showinfo('Kopiert', 'Lernstand kopiert. Du kannst ihn jetzt in unseren Red-Team-Junkie-Chat einfügen.')

    def import_clipboard(self):
        try:
            raw = self.clipboard_get()
        except tk.TclError:
            messagebox.showwarning('Leer', 'Die Zwischenablage enthält keinen Text.')
            return
        self.receive_exchange(raw)

    def import_exchange_file(self):
        file = filedialog.askopenfilename(title='ChatGPT-Austauschdatei', filetypes=[('JSON', '*.json')])
        if not file: return
        try:
            path = Path(file)
            if path.stat().st_size > 1_000_000:
                raise ValueError('Austauschdatei ist zu groß (max. 1 MB).')
            raw = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError, ValueError) as e:
            messagebox.showerror('Lesefehler', str(e)); return
        self.receive_exchange(raw)

    def receive_exchange(self, raw):
        try:
            count = import_chat_exchange(self.data, raw)
            if count:
                save(self.data)
                self.refresh()
            messagebox.showinfo('ChatGPT-Brücke', f'{count} neue Lernjournal-Einträge übernommen.\nXP und Abschlüsse unverändert.')
        except (ValueError, json.JSONDecodeError, OSError) as e:
            messagebox.showerror('Import abgelehnt', str(e))

    def choose_file(self,var):
        name=filedialog.askopenfilename(title='Nachweis wählen')
        if name: var.set(name)

    def pick_mission(self,event=None):
        sel=self.tree.selection()
        if not sel:return
        m=next(x for x in MISSIONS if x[0]==sel[0])
        self.details.set(f'{m[0]} | Gerät: {m[3]} | Auftrag: {m[4]}')
        p=self.data['progress'].get(m[0],{})
        self.note.set(p.get('note',''));self.evidence.set(p.get('evidence',''))
        self.help.set(p.get('help','H2'));self.explained.set(p.get('explained',False))

    def store_mission(self,passed):
        sel=self.tree.selection()
        if not sel:
            messagebox.showwarning('Mission fehlt','Bitte zuerst eine Mission auswählen.');return
        try:
            status=record_result(self.data,sel[0],self.note.get(),self.evidence.get(),self.help.get(),self.explained.get(),passed)
            save(self.data)
            self.refresh()
            messagebox.showinfo('Gespeichert',f'{sel[0]}: {status}\nXP gesamt: {earned_xp(self.data)}')
        except (ValueError,OSError) as e:messagebox.showerror('Kann nicht speichern',str(e))

    def store_journal(self):
        try:
            add_journal(self.data,self.jmid.get(),self.observed.get(),self.understood.get(),self.next_step.get(),self.jhelp.get(),self.j_evidence.get())
            save(self.data)
            for v in [self.observed,self.understood,self.next_step,self.j_evidence]:v.set('')
            self.refresh()
        except (ValueError,OSError) as e:messagebox.showerror('Kann nicht speichern',str(e))

    def refresh(self):
        selection=self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for m in MISSIONS:
            status=self.data['progress'].get(m[0],{}).get('status','offen')
            self.tree.insert('',tk.END,iid=m[0],values=(m[0],m[1],m[2],status))
        if selection and self.tree.exists(selection[0]):self.tree.selection_set(selection[0])
        done=[(m,p) for m,p in self.data['progress'].items() if p.get('status')=='bestanden']
        self.stats.set(f'Missionen nachgewiesen: {len(done)} / {len(MISSIONS)} | XP: {earned_xp(self.data)} | Journaleinträge: {len(self.data["journal"])}')
        report=[]
        for m in MISSIONS:
            p=self.data['progress'].get(m[0],{})
            report.append(f'{m[0]}  {m[1]}   |  {p.get("status","offen")}  |  {p.get("help","–")}')
        self.set_text(self.report,'\n'.join(report))
        journal=self.data['journal'][-30:][::-1]
        self.set_text(self.journal_list,'\n\n'.join(f"{j['date']}  {j['mission']}  [{j['help']}]\nGesehen: {j['observed']}\nVerstanden: {j['understood']}\nNächstes Mal: {j['next_step']}" for j in journal) or 'Noch keine Lernnotizen.')

    def set_text(self,widget,value):
        widget.config(state='normal');widget.delete('1.0',tk.END);widget.insert('1.0',value);widget.config(state='disabled')

    def backup(self):
        if not DATA_FILE.exists():
            messagebox.showinfo('Noch leer','Es wurden noch keine Daten gespeichert.');return
        directory=filedialog.askdirectory(title='Ordner für Backup wählen')
        if directory:
            dst=Path(directory)/f'academy-backup-{datetime.now().strftime("%Y%m%d-%H%M%S")}.json'
            shutil.copy2(DATA_FILE,dst)
            messagebox.showinfo('Backup',f'Backup erstellt:\n{dst}')

    def legacy(self,kind):
        path=filedialog.askopenfilename(title='Alte JSON-Datei auswählen',filetypes=[('JSON','*.json')])
        if not path:return
        try:
            count=import_legacy(self.data,Path(path),kind)
            save(self.data);self.refresh()
            messagebox.showinfo('Importiert',f'Historie gesichert: {count} Einträge. Bisherige XP werden nicht als neue Lern-XP gezählt.')
        except (ValueError,OSError,TypeError,json.JSONDecodeError) as e:messagebox.showerror('Import fehlgeschlagen',str(e))

    def open_folder(self):
        APP_DIR.mkdir(parents=True,exist_ok=True)
        import subprocess
        try:subprocess.Popen(['xdg-open',str(APP_DIR)])
        except OSError:messagebox.showinfo('Datenpfad',str(APP_DIR))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--tab',choices=['missions','journal','bridge'],default='missions')
    parser.add_argument('--check',action='store_true',help='Test without graphics')
    args=parser.parse_args()
    if args.check:
        print('KAGE-LAB Academy OK',len(MISSIONS),'Missionen')
        return
    try:Academy(args.tab).mainloop()
    except tk.TclError as e:
        print('Grafische Oberfläche nicht verfügbar:',e,file=sys.stderr)
        sys.exit(2)

if __name__=='__main__':main()

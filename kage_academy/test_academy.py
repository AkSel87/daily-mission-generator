import tempfile
import unittest
from pathlib import Path
from academy import blank, load, save, earned_xp, record_result, add_journal, import_legacy, import_chat_exchange, export_chat_report
class AcademyTests(unittest.TestCase):
    def test_persistence_and_multiple_entries(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'academy.json'; d=blank()
            add_journal(d,'RTJ-001','Ordner','pwd','cd','H2')
            add_journal(d,'RTJ-002','Datei','cat','nochmal','H1')
            save(d,path); self.assertEqual(len(load(path)['journal']),2)
            save(d,path); self.assertTrue(path.with_suffix('.json.bak').exists())
    def test_xp_requires_actual_evidence(self):
        d=blank()
        with self.assertRaises(ValueError): record_result(d,'RTJ-001','gesehen','','H0',True,True)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'beweis.txt';p.write_text('test')
            record_result(d,'RTJ-001','gesehen',str(p),'H0',True,True)
            self.assertEqual(earned_xp(d),10)
            record_result(d,'RTJ-001','zweiter Versuch',str(p),'H0',True,True)
            self.assertEqual(earned_xp(d),10)
    def test_exchange_import_idempotent_and_no_xp(self):
        import json
        d=blank()
        incoming=json.dumps({'format':'kage_lab_exchange_v1','journal_entries':[{'source_id':'rtj-001-session-a','mission':'RTJ-001','observed':'Ich habe pwd selbst ausgeführt.','understood':'Zeigt aktuellen Ordner','next_step':'cd üben','help':'H1'}]})
        self.assertEqual(import_chat_exchange(d,incoming),1)
        self.assertEqual(import_chat_exchange(d,incoming),0)
        self.assertEqual(len(d['journal']),1)
        self.assertEqual(earned_xp(d),0)
        self.assertIn('RTJ-001',export_chat_report(d))
    def test_exchange_rejects_untrusted_status(self):
        import json
        d=blank()
        incoming=json.dumps({'format':'kage_lab_exchange_v1','journal_entries':[{'source_id':'rtj-001-session-b','mission':'RTJ-404','observed':'ok','help':'H0'}]})
        with self.assertRaises(ValueError): import_chat_exchange(d,incoming)
        self.assertEqual(d['journal'],[])
    def test_legacy_keeps_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'old.json';p.write_text('[{"Datum":"2026-11-21"}]')
            d=blank();self.assertEqual(import_legacy(d,p,'journal'),1)
            self.assertEqual(earned_xp(d),0)
            with self.assertRaises(ValueError):import_legacy(d,p,'journal')
class UpdateTests(unittest.TestCase):
    def test_portfolio_does_not_leak_private_data(self):
        from academy import portfolio_report
        d=blank();d['journal']=[{'observed':'PRIVATE SECRET'}]
        d['progress']['RTJ-011']={'status':'bestanden','help':'H1','note':'PRIVATE SECRET','evidence':'/private/secret.jpg'}
        report=portfolio_report(d)
        self.assertIn('RTJ-011',report)
        self.assertNotIn('PRIVATE',report)
        self.assertNotIn('/private',report)
        d['progress']['RTJ-011']['help']='PRIVATE SECRET'
        self.assertNotIn('PRIVATE',portfolio_report(d))
    def test_old_progress_and_xp_survive_repeat(self):
        d=blank()
        with tempfile.TemporaryDirectory() as td:
            evidence=Path(td)/'e.txt';evidence.write_text('measured')
            record_result(d,'RTJ-011','done',str(evidence),'H2',True,True)
            record_result(d,'RTJ-011','repeating','','H1',False,False)
            self.assertEqual(earned_xp(d),25)
            self.assertEqual(len(d['history']),2)
    def test_plan_ids_and_dates(self):
        import json
        from datetime import date
        from academy import MISSIONS
        plan=json.loads(Path(__file__).with_name('learning_plan.json').read_text())
        known={m[0] for m in MISSIONS}
        self.assertEqual(len(known),19)
        for week in plan['weeks']:
            self.assertEqual(date.fromisoformat(week['start']).weekday(),0)
            self.assertEqual(len(week['days']),6)
            self.assertTrue(set(week['missions']) <= known)
    def test_existing_save_roundtrip(self):
        d=blank();d['journal']=[{'id':'old','date':'2026-11-21','mission':'RTJ-001','observed':'importtest','understood':'','next_step':'','help':'H2','evidence':''}]
        d['legacy_snapshots']=[{'data':{'xp':123}}]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'academy.json';save(d,path)
            self.assertEqual(load(path),d)
            self.assertEqual(earned_xp(load(path)),0)

if __name__=='__main__':unittest.main()


"""Create a demo database: 1 professor, 5 students, ~22 sheets, ratings, comments, chat.

Usage:  python seed.py
WARNING: it EMPTIES the existing database and the uploaded files (demo data only).
Random passwords are written to DEMO_ACCOUNTS.txt (ignored by git), never printed.
"""
import random
import secrets
import textwrap
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import BASE_DIR, create_app
from db import get_db

SCHOOL = "Liceo Tecnologico Jean Moulin"
CLASS_TERMINALE = "TSTI2D2"
CLASS_PRIMA = "1STI2D1"

TEACHER = ("prof_conti", "marta.conti@studiainsieme.test")
# (username, email, class, level) - all names are invented
STUDENTS = [
    ("Giulia_Ferri", "giulia.ferri@studiainsieme.test", CLASS_TERMINALE, "terminale"),
    ("Marco_Bellini", "marco.bellini@studiainsieme.test", CLASS_TERMINALE, "terminale"),
    ("Sara_Moretti", "sara.moretti@studiainsieme.test", CLASS_TERMINALE, "terminale"),
    ("Luca_Greco", "luca.greco@studiainsieme.test", CLASS_PRIMA, "prima"),
    ("Elena_Costa", "elena.costa@studiainsieme.test", CLASS_PRIMA, "prima"),
]

# (author index, subject, level, title, topic, content, with_pdf, days_ago, reviewed)
SHEETS = [
    (0, "Matematica", "terminale", "Derivate: le regole fondamentali", "Derivate",
     "La derivata di f in x0 è il limite del rapporto incrementale quando h tende a 0.\n\n"
     "Regole principali:\n- D(k) = 0 (costante)\n- D(x^n) = n·x^(n-1)\n- D(sin x) = cos x; D(cos x) = -sin x\n"
     "- D(e^x) = e^x; D(ln x) = 1/x\n- Somma: (f+g)' = f' + g'\n- Prodotto: (f·g)' = f'g + fg'\n"
     "- Quoziente: (f/g)' = (f'g - fg') / g²\n- Funzione composta: [f(g(x))]' = f'(g(x))·g'(x)\n\n"
     "Esempio: f(x) = x²·sin x  ->  f'(x) = 2x·sin x + x²·cos x.", True, 12, 1),
    (1, "Matematica", "terminale", "Integrali: dalla primitiva all'area", "Integrali",
     "Una primitiva di f è una funzione F tale che F' = f. L'integrale indefinito è l'insieme di tutte le primitive: F(x) + c.\n\n"
     "Integrali immediati:\n- ∫ x^n dx = x^(n+1)/(n+1) + c (n diverso da -1)\n- ∫ 1/x dx = ln|x| + c\n- ∫ e^x dx = e^x + c\n- ∫ cos x dx = sin x + c\n\n"
     "Teorema fondamentale del calcolo: ∫ da a a b di f(x) dx = F(b) - F(a).\n"
     "L'integrale definito, se f è positiva, è l'area sotto la curva.", False, 10, 1),
    (3, "Matematica", "prima", "Equazioni di secondo grado", "Equazioni",
     "Forma generale: ax² + bx + c = 0, con a diverso da 0.\n\nDiscriminante: Δ = b² - 4ac\n"
     "- Δ > 0: due soluzioni reali x = (-b ± √Δ) / 2a\n- Δ = 0: una soluzione doppia x = -b / 2a\n- Δ < 0: nessuna soluzione reale\n\n"
     "Esempio: x² - 5x + 6 = 0 -> Δ = 25 - 24 = 1 -> x = (5 ± 1)/2 -> x = 2 oppure x = 3.\n"
     "Controllo rapido: somma delle radici = -b/a, prodotto = c/a.", False, 20, 1),
    (2, "Fisica", "terminale", "Legge di Ohm e circuiti", "Elettricità",
     "Legge di Ohm: V = R · I  (tensione in volt, resistenza in ohm, corrente in ampere).\n\n"
     "Resistenze in serie: R_tot = R1 + R2 + ... La corrente è la stessa, le tensioni si sommano.\n"
     "Resistenze in parallelo: 1/R_tot = 1/R1 + 1/R2 + ... La tensione è la stessa, le correnti si sommano.\n\n"
     "Potenza elettrica: P = V · I = R · I² = V² / R (in watt).\n"
     "Esempio: 12 V su 4 ohm -> I = 3 A e P = 36 W.", True, 9, 1),
    (4, "Fisica", "prima", "Le tre leggi di Newton", "Dinamica",
     "1. Principio d'inerzia: un corpo resta fermo o in moto rettilineo uniforme se la forza totale è nulla.\n"
     "2. F = m · a: la forza totale è uguale alla massa per l'accelerazione.\n"
     "3. Azione e reazione: a ogni forza corrisponde una forza uguale e contraria su un altro corpo.\n\n"
     "Attenzione: il peso P = m · g (g ≈ 9,8 m/s²) è una forza; la massa si misura in kg.\n"
     "Esempio: un carrello di 2 kg spinto con 6 N accelera di 3 m/s².", False, 18, 1),
    (1, "Fisica", "terminale", "Energia cinetica e potenziale", "Energia",
     "Energia cinetica: Ec = ½ · m · v².\nEnergia potenziale gravitazionale: Ep = m · g · h.\n\n"
     "Conservazione dell'energia meccanica: se non c'è attrito, Ec + Ep resta costante.\n"
     "Lavoro di una forza: L = F · s · cos(α); il lavoro totale è uguale alla variazione di energia cinetica.\n\n"
     "Esempio: un oggetto cade da 5 m -> v = √(2·g·h) ≈ 9,9 m/s.", False, 7, 1),
    (2, "Storia", "terminale", "La Prima guerra mondiale: cause e fasi", "Novecento",
     "Cause: rivalità tra imperi, corsa agli armamenti, sistema delle alleanze (Triplice Alleanza e Triplice Intesa), nazionalismi.\n"
     "Scintilla: l'attentato di Sarajevo, 28 giugno 1914.\n\n"
     "Fasi:\n- 1914: guerra di movimento, poi guerra di trincea\n- 1915: l'Italia entra in guerra con l'Intesa\n"
     "- 1917: ingresso degli Stati Uniti, uscita della Russia\n- 1918: armistizio l'11 novembre\n\n"
     "Conseguenze: trattato di Versailles (1919), nascita di nuovi Stati, crisi economica e sociale.", True, 15, 1),
    (3, "Storia", "prima", "La Rivoluzione francese", "Età moderna",
     "Contesto: crisi finanziaria dello Stato e società divisa in tre ordini (clero, nobiltà, Terzo stato).\n\n"
     "Date chiave:\n- 1789: Stati generali, presa della Bastiglia (14 luglio), Dichiarazione dei diritti dell'uomo e del cittadino\n"
     "- 1792: nasce la Repubblica\n- 1793-94: il Terrore\n- 1799: colpo di Stato di Napoleone\n\n"
     "Idee principali: libertà, uguaglianza, fratellanza; sovranità del popolo.", False, 16, 1),
    (0, "Storia", "terminale", "La Guerra fredda in breve", "Novecento",
     "Dopo il 1945 il mondo si divide in due blocchi: USA (NATO, capitalismo) e URSS (Patto di Varsavia, comunismo).\n\n"
     "Eventi: blocco di Berlino (1948), guerra di Corea, costruzione del Muro (1961), crisi dei missili di Cuba (1962), guerra del Vietnam.\n"
     "Fine: caduta del Muro (1989) e dissoluzione dell'URSS (1991).\n\nParola chiave: equilibrio del terrore (deterrenza nucleare).", False, 5, 1),
    (4, "Inglese", "terminale", "Present perfect e past simple", "Grammatica",
     "Present perfect = have/has + participio passato. Si usa per:\n- esperienze di vita: I have visited London.\n"
     "- azioni passate con effetti sul presente: I have lost my phone.\n- azioni iniziate nel passato e ancora in corso: She has lived here for 3 years.\n\n"
     "Past simple: azione finita in un momento preciso del passato (yesterday, in 2019, last week): I visited London in 2019.\n\n"
     "Parole spia: ever, never, already, yet, just, since, for  ->  present perfect.", False, 11, 1),
    (3, "Inglese", "prima", "Phrasal verbs utili per il digitale", "Vocabolario",
     "- log in / log out = accedere / uscire\n- sign up = registrarsi\n- set up = installare, configurare\n- back up = fare una copia di sicurezza\n"
     "- turn on / turn off = accendere / spegnere\n- scroll down = scorrere verso il basso\n- look up = cercare (un'informazione)\n- plug in = collegare\n\n"
     "Esempio: Remember to back up your files before you set up the new laptop.", False, 14, 1),
    (2, "Inglese", "terminale", "Come scrivere un'email formale", "Writing",
     "Struttura:\n1. Subject chiaro (Application for ...)\n2. Saluto: Dear Mr/Ms + cognome (Dear Sir or Madam se non conosci il nome)\n"
     "3. Motivo: I am writing to ask / to inform you ...\n4. Dettagli in 2 brevi paragrafi\n5. Chiusura: I look forward to hearing from you.\n6. Yours sincerely, + nome\n\n"
     "Evita le forme contratte (I'm, don't) e il tono troppo familiare.", True, 4, 1),
    (1, "Italiano", "terminale", "Giovanni Verga e il Verismo", "Letteratura",
     "Il Verismo nasce in Italia dopo il 1870, ispirato al Naturalismo francese. Lo scrittore deve rappresentare la realtà in modo oggettivo, senza intervenire.\n\n"
     "Tecniche di Verga: impersonalità, discorso indiretto libero, regressione del narratore al livello dei personaggi.\n"
     "Opere: Vita dei campi (1880), I Malavoglia (1881), Novelle rusticane, Mastro-don Gesualdo (1889).\n"
     "Tema centrale: la «fiumana del progresso» e la religione della roba.", False, 8, 1),
    (4, "Italiano", "prima", "La struttura dell'Inferno di Dante", "Letteratura",
     "L'Inferno è una voragine a forma di cono con nove cerchi, sempre più stretti verso il centro della Terra.\n\n"
     "- Antinferno: gli ignavi\n- Cerchio 1: Limbo\n- Cerchi 2-5: incontinenti (lussuriosi, golosi, avari e prodighi, iracondi)\n"
     "- Cerchi 6-7: eretici e violenti\n- Cerchi 8-9: fraudolenti e traditori (Lucifero)\n\n"
     "Legge del contrappasso: la pena è legata al peccato per somiglianza o per contrasto.", False, 19, 1),
    (2, "Tecnologia", "terminale", "Le fonti di energia rinnovabili", "Energia",
     "Fonti rinnovabili: si rigenerano in tempi brevi. Solare (fotovoltaico e termico), eolica, idroelettrica, geotermica, biomasse.\n\n"
     "Vantaggi: poche emissioni di CO2, risorsa inesauribile.\nLimiti: produzione irregolare (sole e vento), costo iniziale, necessità di accumulo (batterie, idrogeno).\n\n"
     "Formula utile: energia = potenza × tempo (kWh). Un pannello da 300 W per 5 ore di sole produce 1,5 kWh.", True, 6, 1),
    (3, "Tecnologia", "prima", "Il ciclo di vita di un prodotto", "Progettazione",
     "Fasi: idea e analisi dei bisogni, progettazione, produzione, distribuzione, uso, fine vita (riciclo o smaltimento).\n\n"
     "L'analisi del ciclo di vita (LCA) misura l'impatto ambientale in ogni fase.\n"
     "Eco-progettazione: usare materiali riciclabili, ridurre il peso, rendere il prodotto riparabile.\n\nEsempio: lo smartphone, con batteria sostituibile e materiali recuperabili.", False, 1, 0),
    (0, "Informatica", "terminale", "Sicurezza informatica: password e phishing", "Cittadinanza digitale",
     "Una buona password: almeno 12 caratteri, lettere, numeri e simboli, diversa per ogni servizio. Meglio una frase lunga che una parola breve.\n"
     "Usa un gestore di password e l'autenticazione a due fattori (2FA).\n\n"
     "Phishing: messaggi falsi che imitano banche o servizi per rubare i dati.\nSegnali: urgenza, errori di scrittura, link strani, richiesta di password.\n"
     "Regola d'oro: non cliccare, controlla l'indirizzo e vai direttamente sul sito ufficiale.", True, 3, 1),
    (4, "Informatica", "prima", "Il sistema binario", "Numerazione",
     "Il sistema binario usa solo le cifre 0 e 1 (bit). 8 bit = 1 byte.\n\nDa binario a decimale: 1011 = 1·8 + 0·4 + 1·2 + 1·1 = 11.\n"
     "Da decimale a binario: dividi per 2 e leggi i resti dal basso verso l'alto. 13 -> 1101.\n\n"
     "Potenze di 2 da ricordare: 1, 2, 4, 8, 16, 32, 64, 128, 256.\nIl codice ASCII associa un numero a ogni carattere: 'A' = 65.", False, 13, 1),
    (1, "Informatica", "prima", "Ordinamento a bolle (bubble sort)", "Algoritmi",
     "Idea: confronta le coppie di elementi vicini e scambiali se sono nell'ordine sbagliato; ripeti finché non ci sono più scambi.\n\n"
     "Pseudocodice:\nripeti\n  scambiato = falso\n  per i da 0 a n-2:\n    se v[i] > v[i+1]: scambia, scambiato = vero\nfinché scambiato = falso\n\n"
     "Complessità: O(n²) nel caso peggiore. Semplice ma lento per liste grandi.", False, 17, 1),
    (3, "Chimica", "prima", "La tavola periodica", "Elementi",
     "Gli elementi sono ordinati per numero atomico crescente (numero di protoni).\n- Righe = periodi; colonne = gruppi.\n"
     "- Gli elementi dello stesso gruppo hanno proprietà simili (stessi elettroni esterni).\n- A sinistra i metalli, a destra i non metalli, in mezzo i semimetalli.\n\n"
     "Gruppi famosi: alcalini (1), alogeni (17), gas nobili (18).\nTendenze: l'elettronegatività aumenta verso destra e verso l'alto.", False, 21, 1),
    (2, "Chimica", "terminale", "pH: acidi e basi", "Soluzioni",
     "pH = -log[H+]. A 25 °C: pH < 7 acido, pH = 7 neutro, pH > 7 basico.\n\n"
     "Ogni unità di pH corrisponde a un fattore 10 nella concentrazione di ioni H+.\nEsempi: succo di limone ≈ 2, acqua pura = 7, candeggina ≈ 12.\n\n"
     "Neutralizzazione: acido + base -> sale + acqua. Esempio: HCl + NaOH -> NaCl + H2O.", False, 2, 1),
    (4, "Fisica", "prima", "Appunti veloci di Fisica (da completare)", "Misure",
     "formule: v = s/t, a = v/t, F = m a. il resto lo scrivo dopo, ora non ho tempo", False, 1, 0),
]

COMMENTS = [
    "Molto chiara, grazie! Mi ha aiutato prima del compito.",
    "Bella scheda, aggiungerei qualche esempio svolto.",
    "Ottimo riassunto, ben organizzato.",
    "Utile! Ho corretto un errore sul mio quaderno grazie a questa scheda.",
    "Perfetta per il ripasso del fine settimana.",
    "Si capisce bene, ma il file è un po' piccolo da leggere.",
    "Grazie per aver condiviso, ora mi è tutto più chiaro.",
    "Mi piacerebbe vedere anche qualche esercizio.",
]

# (subject, class, [(student index, minutes ago, text)])
CHAT = [
    ("Matematica", CLASS_TERMINALE, [
        (0, 95, "Ciao a tutti! Qualcuno ha capito l'esercizio 12 sulle derivate composte?"),
        (1, 88, "Sì, devi derivare prima la funzione esterna e poi moltiplicare per la derivata di quella interna."),
        (0, 85, "Ah ecco, dimenticavo il secondo passaggio. Grazie Marco!"),
        (2, 60, "Ho caricato una scheda sugli integrali, se vi serve per il compito di venerdì."),
        (1, 52, "Grazie Sara, la guardo stasera."),
        (0, 20, "Il compito è sulle derivate o anche sugli integrali?"),
        (2, 14, "Su tutti e due, ha detto la prof. Conti."),
    ]),
    ("Fisica", CLASS_TERMINALE, [
        (2, 200, "Qualcuno ha le soluzioni del problema sul circuito in parallelo?"),
        (1, 180, "Io ho trovato R_tot = 2 ohm. Voi?"),
        (2, 170, "Anch'io! Perfetto, grazie."),
        (0, 40, "Ricordate di portare la calcolatrice per il laboratorio di domani."),
    ]),
    ("Tecnologia", CLASS_TERMINALE, [
        (1, 300, "Per la presentazione sul ciclo di vita scegliamo lo smartphone?"),
        (0, 290, "Mi sembra una buona idea, tutti lo conosciamo."),
        (2, 280, "D'accordo. Preparo io le slide sul riciclo."),
    ]),
    ("Inglese", CLASS_PRIMA, [
        (3, 500, "Do you remember the homework for Monday?"),
        (4, 470, "Yes! We have to write a short email to a company."),
        (3, 460, "Thanks Elena, I will use the formal email sheet."),
    ]),
]


def ts(days=0, minutes=0):
    moment = datetime.now() - timedelta(days=days, minutes=minutes)
    return moment.strftime("%Y-%m-%d %H:%M:%S")


def make_pdf(title, text):
    """Build a tiny valid one-page PDF (no library needed)."""
    def esc(value):
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    lines = []
    for paragraph in text.split("\n"):
        lines.extend(textwrap.wrap(paragraph, 85) or [""])
    ops = ["BT", "/F1 18 Tf", "56 790 Td", f"({esc(title)}) Tj", "/F1 11 Tf", "0 -30 Td", "15 TL"]
    ops += [f"({esc(line)}) '" for line in lines[:45]]
    ops.append("ET")
    stream = "\n".join(ops).encode("cp1252", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        pdf += b"%010d 00000 n \n" % offset
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return pdf


def main():
    rng = random.Random(2026)  # fixed seed: same demo content every time
    app = create_app()
    upload_dir = Path(app.config["UPLOAD_DIR"])

    with app.app_context():
        db = get_db()
        # Start from an empty database and empty upload folder.
        for table in ("reports", "notifications", "messages", "comments", "ratings", "sheets", "users"):
            db.execute(f"DELETE FROM {table}")
        db.execute("DELETE FROM sqlite_sequence")
        for old in upload_dir.glob("*"):
            if old.is_file():
                old.unlink()

        accounts = []

        def add_user(username, email, role, class_name, level):
            password = secrets.token_urlsafe(9)
            cursor = db.execute(
                "INSERT INTO users (username, email, password_hash, role, school, class_name,"
                " level, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (username, email, generate_password_hash(password), role, SCHOOL, class_name,
                 level, ts(days=30)))
            accounts.append((role, username, email, password))
            return cursor.lastrowid

        teacher_id = add_user(TEACHER[0], TEACHER[1], "professore", "", None)
        student_ids = [add_user(u, e, "studente", c, lv) for u, e, c, lv in STUDENTS]
        names = {sid: student[0] for sid, student in zip(student_ids, STUDENTS)}

        for author, subject, level, title, topic, content, with_pdf, days, reviewed in SHEETS:
            original = stored = None
            if with_pdf:
                original = title.lower().replace(" ", "_").replace(":", "").replace("'", "")[:40] + ".pdf"
                stored = f"{uuid.uuid4().hex}.pdf"
                (upload_dir / stored).write_bytes(make_pdf(title, content))
            created = ts(days=days, minutes=rng.randint(0, 600))
            sheet_id = db.execute(
                "INSERT INTO sheets (author_id, title, subject, topic, level, content, original_name,"
                " stored_name, reviewed, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (student_ids[author], title, subject, topic, level, content, original, stored,
                 reviewed, created, created)).lastrowid

            # 2-4 ratings from other students, some with a comment (and a notification).
            if title.startswith("Appunti veloci"):
                raters = [(student_ids[2], 1, "Troppo breve, mancano spiegazioni.")]
            else:
                others = [sid for sid in student_ids if sid != student_ids[author]]
                raters = [(sid, rng.choice([3, 4, 4, 5, 5, 5]),
                           rng.choice(COMMENTS) if rng.random() < 0.6 else None)
                          for sid in rng.sample(others, rng.randint(2, 4))]
            for rater_id, stars, comment in raters:
                when = ts(days=max(days - 1, 0), minutes=rng.randint(0, 300))
                db.execute("INSERT INTO ratings (sheet_id, user_id, stars, created_at) VALUES (?, ?, ?, ?)",
                           (sheet_id, rater_id, stars, when))
                if comment:
                    db.execute("INSERT INTO comments (sheet_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                               (sheet_id, rater_id, comment, when))
                rater_name = names[rater_id]
                verb = "ha votato e commentato" if comment else "ha votato"
                db.execute(
                    "INSERT INTO notifications (user_id, kind, message, link, is_read, created_at)"
                    " VALUES (?, 'sheet', ?, ?, ?, ?)",
                    (student_ids[author], f"{rater_name} {verb} la tua scheda «{title}» ({stars}/5).",
                     f"/schede/{sheet_id}#commenti", 1 if days > 4 else 0, when))

        # One open report to show the moderation screen.
        draft_id = db.execute("SELECT id FROM sheets WHERE title LIKE 'Appunti veloci%'").fetchone()[0]
        db.execute("INSERT INTO reports (reporter_id, target_type, target_id, reason, created_at)"
                   " VALUES (?, 'sheet', ?, ?, ?)",
                   (student_ids[1], draft_id, "Contenuto incompleto e poco utile", ts(minutes=40)))

        # Chat messages (+ one notification for the student who is answered).
        for subject, class_name, messages in CHAT:
            for index, minutes, text in messages:
                db.execute(
                    "INSERT INTO messages (user_id, school, class_name, subject, body, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (student_ids[index], SCHOOL, class_name, subject, text, ts(minutes=minutes)))
        db.execute(
            "INSERT INTO notifications (user_id, kind, message, link, is_read, created_at)"
            " VALUES (?, 'chat', ?, ?, 0, ?)",
            (student_ids[0], "Sara_Moretti ha scritto nella chat di Matematica (TSTI2D2).",
             "/chat/Matematica", ts(minutes=14)))
        db.commit()

    out = BASE_DIR / "DEMO_ACCOUNTS.txt"
    lines = ["Account di demo di StudiaInsieme (file locale, NON condividerlo)",
             f"Scuola: {SCHOOL}   Classi: {CLASS_TERMINALE} (terminale), {CLASS_PRIMA} (prima)", ""]
    for role, username, email, password in accounts:
        lines.append(f"{role:<10} utente: {username:<14} email: {email:<38} password: {password}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Base di demo creata: {len(accounts)} account, {len(SHEETS)} schede.")
    print(f"Le password sono nel file {out.name}.")


if __name__ == "__main__":
    main()

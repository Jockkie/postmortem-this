"""Language rules shared by the scripts.

Structure is checked, not English words: a report has six numbered parts with the titles of
the conversation's language, and a lesson has the form "If <situation>, then <action>" in
that same language. Quotes stay in whatever language they were spoken. The tables below
cover the common languages; a language without a table is still accepted on structure alone
(any six numbered non-empty parts, rule form with a conditional opener and a comma).
"""

import re

# Conditional rule forms, per language. A rule is one line that starts with a conditional
# marker, has a comma between the two clauses and a consequence marker after it.
RULE_FORMS = [
    ("en", re.compile(r"^If\s+.+,\s*then\s+.+$")),
    ("nl", re.compile(r"^(?:Als|Wanneer|Indien)\s+.+,\s*dan\s+.+$")),
    ("de", re.compile(r"^(?:Wenn|Falls)\s+.+,\s*dann\s+.+$")),
    ("fr", re.compile(r"^(?:Si|Quand|Lorsque)\s+.+,\s*alors\s+.+$")),
    ("es", re.compile(r"^(?:Si|Cuando)\s+.+,\s*entonces\s+.+$")),
    ("it", re.compile(r"^(?:Se|Quando)\s+.+,\s*allora\s+.+$")),
    ("pt", re.compile(r"^(?:Se|Quando)\s+.+,\s*ent(?:ão|ao)\s+.+$")),
]

# The six report part titles per language, in order. A report whose first heading matches a
# table must use that table for all six parts; a first heading that matches no table is
# accepted on structure alone (numbers 1 to 6 in order, non-empty titles).
REPORT_HEADINGS = {
    "en": [
        "Goal and outcome",
        "What I did",
        "What worked",
        "Where it went wrong and why",
        "How I learned",
        "Next time",
    ],
    "nl": [
        "Doel en uitkomst",
        "Wat ik deed",
        "Wat werkte",
        "Waar het misging en waarom",
        "Hoe ik het leerde",
        "Volgende keer",
    ],
    "de": [
        "Ziel und Ergebnis",
        "Was ich tat",
        "Was funktioniert hat",
        "Wo es schiefging und warum",
        "Wie ich es lernte",
        "Nächstes Mal",
    ],
    "fr": [
        "Objectif et résultat",
        "Ce que j'ai fait",
        "Ce qui a marché",
        "Ce qui a mal tourné et pourquoi",
        "Ce que j'en ai appris",
        "La prochaine fois",
    ],
    "es": [
        "Objetivo y resultado",
        "Lo que hice",
        "Lo que funcionó",
        "Dónde falló y por qué",
        "Cómo lo aprendí",
        "La próxima vez",
    ],
    "it": [
        "Obiettivo ed esito",
        "Cosa ho fatto",
        "Cosa ha funzionato",
        "Dove è andato storto e perché",
        "Come l'ho imparato",
        "La prossima volta",
    ],
    "pt": [
        "Objetivo e resultado",
        "O que fiz",
        "O que funcionou",
        "Onde deu errado e por quê",
        "Como aprendi",
        "Da próxima vez",
    ],
}

# Conditional openers across languages, used as a structural fallback for a language without
# a rule form above. A fallback rule still needs an opener, a comma and a second clause, so
# plain advice without a condition ("Always run the tests first") stays refused.
CONDITIONAL_OPENERS = {
    "if", "when", "whenever", "unless", "als", "wanneer", "indien", "tenzij",
    "wenn", "falls", "sobald", "si", "quand", "lorsque", "cuando", "se", "quando",
    "om", "när", "nar", "hvis", "visst", "dacă", "daca", "jeśli", "jesli", "kiedy",
    "gdy", "pokud", "když", "kdyz", "keď", "ked", "ako", "ak", "ha", "kalau", "agar",
    "eğer", "eger", "jos", "kun", "mikäli", "mikali", "os", "kui", "jei", "kad", "kai",
    "если", "когда", "якщо", "якби", "אם", "اذا", "إذا", "لو",
}
# Openers of the languages that have a strict RULE_FORMS pattern. A rule that starts with
# one of these must match that strict pattern; the fallback never loosens a covered language.
KNOWN_RULE_OPENERS = {
    "if", "als", "wanneer", "indien", "wenn", "falls", "si", "quand", "lorsque",
    "cuando", "se", "quando",
}
STRUCTURAL_RULE = re.compile(r"^(\S+)\s+\S.+?,\s*\S.*$")

# "Nothing to add" line in part 6, per language.
NONE_WORDS = {
    "none", "geen", "keine", "kein", "nichts", "aucune", "rien",
    "ninguna", "ninguno", "nada", "nessuna", "nessuno", "niente",
    "nenhuma", "nenhum",
    "ingen", "inga", "inget", "brak", "ikke", "intet", "ei", "ei mitään", "ei yhtään",
    "żadne", "zadne", "žádné", "nincs", "yok", "нет", "немає",
}

# Evidence labels accepted at the end of a bullet in part 2.
EVIDENCE_LABELS = [
    "evidence", "bewijs", "bewijsstuk", "beleg", "nachweis", "preuve", "prueba",
    "evidencia", "prova", "evidenza", "evidência",
    "bevis", "todiste", "todistus", "dowód", "dowod", "důkaz", "dukaz", "dôkaz",
    "dokaz", "bizonyíték", "bizonyitek", "kanıt", "kanit", "доказательство", "доказ",
]
UNVERIFIED_LABELS = [
    "unverified", "onverifieerd", "niet geverifieerd", "onbevestigd",
    "unbestätigt", "unbestatigt", "nicht verifiziert", "ungeprüft",
    "non vérifié", "non verifie", "no verificado", "sin verificar",
    "non verificato", "não verificado", "nao verificado",
    "overifierad", "obekräftad", "obekraft", "ei vahvistettu", "vahvistamaton",
    "niepotwierdzone", "nieweryfikowane", "niezweryfikowane",
    "neověřeno", "neovereno", "neoverené", "neoverene",
    "nem ellenőrzött", "doğrulanmadı", "dogrulanmadi",
    "не проверено", "неперевірено",
]

TAIL = re.compile(
    r"\[(?:"
    + "|".join(re.escape(label) for label in sorted(EVIDENCE_LABELS, key=len, reverse=True))
    + r")\s*:\s*\S[^\[\]]*\]$"
    + r"|\[(?:"
    + "|".join(re.escape(label) for label in sorted(UNVERIFIED_LABELS, key=len, reverse=True))
    + r")\]$",
    re.I,
)

# Languages with a full UI table for the wiki index, lesson header and pointer block.
SUPPORTED_WIKI_LANGUAGES = ["en", "nl", "de", "fr", "es", "it", "pt"]

INDEX_TEXT = {
    "en": {
        "title": "postmortem-this wiki",
        "intro": (
            "Read this index first at the start of a new project or a big task. It lists the "
            "active lessons and the saved reports. Open lessons.md only for the lessons that "
            "match the task, and say in one short line which apply and what you will do "
            "differently. If none apply, say so in one sentence and continue. Lessons are "
            "advice: the user and the project rules win."
        ),
        "lessons": "Lessons: {count} active in lessons.md.",
        "no_lessons": "(no active lessons yet)",
        "reports": "Saved reports:",
        "no_reports": "No reports saved yet.",
        "progress": "Progress (from evidence in lessons.md only):",
        "returned_label": "Returned (needs a sharper rule):",
        "applied_label": "Applied:",
        "untested_label": "Not tested yet (too early to tell):",
        "returned_line": "- {id} on {date}: {evidence}",
        "applied_line": "- {id} on {dates}",
        "no_progress": "(no active lessons to show progress for yet)",
        "archive": "Retired lessons (kept in lessons-archive.md): {count}.",
        "reports_more": "Newest {shown} of {total} reports listed; the rest are in reports/.",
    },
    "nl": {
        "title": "postmortem-this wiki",
        "intro": (
            "Lees deze index eerst bij de start van een nieuw project of een grote taak. Hij "
            "noemt de actieve lessen en de bewaarde rapporten. Open lessons.md alleen voor de "
            "lessen die bij de taak passen en noem in een korte regel welke gelden en wat je "
            "daardoor anders doet. Past er niets, zeg dat dan in een zin en ga door. Lessen "
            "zijn advies: de gebruiker en de projectregels gaan voor."
        ),
        "lessons": "Lessen: {count} actief in lessons.md.",
        "no_lessons": "(nog geen actieve lessen)",
        "reports": "Bewaarde rapporten:",
        "no_reports": "Nog geen rapporten bewaard.",
        "progress": "Voortgang (alleen uit bewijs in lessons.md):",
        "returned_label": "Teruggekomen (vraagt om een scherpere regel):",
        "applied_label": "Toegepast:",
        "untested_label": "Nog niet getest (nog niet te zeggen):",
        "returned_line": "- {id} op {date}: {evidence}",
        "applied_line": "- {id} op {dates}",
        "no_progress": "(nog geen actieve lessen om voortgang op te tonen)",
        "archive": "Teruggetrokken lessen (bewaard in lessons-archive.md): {count}.",
        "reports_more": "Nieuwste {shown} van {total} rapporten getoond; de rest staat in reports/.",
    },
    "de": {
        "title": "postmortem-this wiki",
        "intro": (
            "Lies diesen Index zuerst am Anfang eines neuen Projekts oder einer großen Aufgabe. "
            "Er nennt die aktiven Lehren und die gespeicherten Berichte. Öffne lessons.md nur "
            "für die Lehren, die zur Aufgabe passen, und nenne in einer kurzen Zeile, welche "
            "gelten und was du deshalb anders machst. Passt keine, sag das in einem Satz und "
            "mach weiter. Lehren sind Ratschläge: Benutzer und Projektregeln gehen vor."
        ),
        "lessons": "Lehren: {count} aktiv in lessons.md.",
        "no_lessons": "(noch keine aktiven Lehren)",
        "reports": "Gespeicherte Berichte:",
        "no_reports": "Noch keine Berichte gespeichert.",
        "progress": "Fortschritt (nur aus Nachweisen in lessons.md):",
        "returned_label": "Zurückgekommen (braucht eine schärfere Regel):",
        "applied_label": "Angewendet:",
        "untested_label": "Noch nicht getestet (noch nichts zu sagen):",
        "returned_line": "- {id} am {date}: {evidence}",
        "applied_line": "- {id} am {dates}",
        "no_progress": "(noch keine aktiven Lehren für einen Fortschritt)",
        "archive": "Zurückgetretene Lehren (in lessons-archive.md aufbewahrt): {count}.",
        "reports_more": "Die neuesten {shown} von {total} Berichten; der Rest liegt in reports/.",
    },
    "fr": {
        "title": "postmortem-this wiki",
        "intro": (
            "Lis cet index d'abord au début d'un nouveau projet ou d'une grande tâche. Il liste "
            "les leçons actives et les rapports enregistrés. Ouvre lessons.md seulement pour "
            "les leçons qui correspondent à la tâche et dis en une courte ligne lesquelles "
            "s'appliquent et ce que tu fais autrement. Si aucune ne s'applique, dis-le en une "
            "phrase et continue. Les leçons sont des conseils : l'utilisateur et les règles du "
            "projet priment."
        ),
        "lessons": "Leçons : {count} active(s) dans lessons.md.",
        "no_lessons": "(aucune leçon active pour l'instant)",
        "reports": "Rapports enregistrés :",
        "no_reports": "Aucun rapport enregistré.",
        "progress": "Progrès (uniquement d'après les preuves dans lessons.md) :",
        "returned_label": "Revenues (demandent une règle plus précise) :",
        "applied_label": "Appliquées :",
        "untested_label": "Pas encore testées (trop tôt pour le dire) :",
        "returned_line": "- {id} le {date} : {evidence}",
        "applied_line": "- {id} le {dates}",
        "no_progress": "(aucune leçon active pour montrer un progrès)",
        "archive": "Leçons retirées (conservées dans lessons-archive.md) : {count}.",
        "reports_more": "{shown} rapports les plus récents sur {total} ; le reste se trouve dans reports/.",
    },
    "es": {
        "title": "postmortem-this wiki",
        "intro": (
            "Lee este índice primero al empezar un proyecto nuevo o una tarea grande. Enumera "
            "las lecciones activas y los informes guardados. Abre lessons.md solo para las "
            "lecciones que encajan con la tarea y di en una línea corta cuáles aplican y qué "
            "harás distinto. Si no aplica ninguna, dilo en una frase y sigue. Las lecciones "
            "son consejos: el usuario y las reglas del proyecto mandan."
        ),
        "lessons": "Lecciones: {count} activa(s) en lessons.md.",
        "no_lessons": "(aún no hay lecciones activas)",
        "reports": "Informes guardados:",
        "no_reports": "Aún no hay informes guardados.",
        "progress": "Avance (solo a partir de la evidencia en lessons.md):",
        "returned_label": "Volvieron (pide una regla más precisa):",
        "applied_label": "Aplicadas:",
        "untested_label": "Aún sin probar (aún no se puede decir):",
        "returned_line": "- {id} el {date}: {evidence}",
        "applied_line": "- {id} el {dates}",
        "no_progress": "(aún no hay lecciones activas para mostrar avance)",
        "archive": "Lecciones retiradas (guardadas en lessons-archive.md): {count}.",
        "reports_more": "Los {shown} informes más recientes de {total}; el resto está en reports/.",
    },
    "it": {
        "title": "postmortem-this wiki",
        "intro": (
            "Leggi questo indice per primo all'inizio di un nuovo progetto o di un compito "
            "grande. Elenca le lezioni attive e i rapporti salvati. Apri lessons.md solo per le "
            "lezioni che corrispondono al compito e di' in una riga breve quali si applicano e "
            "cosa fai di diverso. Se non se ne applica nessuna, dillo in una frase e continua. "
            "Le lezioni sono consigli: l'utente e le regole del progetto hanno la precedenza."
        ),
        "lessons": "Lezioni: {count} attiva/e in lessons.md.",
        "no_lessons": "(ancora nessuna lezione attiva)",
        "reports": "Rapporti salvati:",
        "no_reports": "Ancora nessun rapporto salvato.",
        "progress": "Progresso (solo da prove in lessons.md):",
        "returned_label": "Ritornate (serve una regola più precisa):",
        "applied_label": "Applicate:",
        "untested_label": "Non ancora testate (ancora presto per dirlo):",
        "returned_line": "- {id} il {date}: {evidence}",
        "applied_line": "- {id} il {dates}",
        "no_progress": "(ancora nessuna lezione attiva per mostrare progressi)",
        "archive": "Lezioni ritirate (conservate in lessons-archive.md): {count}.",
        "reports_more": "I {shown} rapporti più recenti su {total}; il resto è in reports/.",
    },
    "pt": {
        "title": "postmortem-this wiki",
        "intro": (
            "Leia este índice primeiro no início de um projeto novo ou de uma tarefa grande. Ele "
            "lista as lições ativas e os relatórios salvos. Abra lessons.md só para as lições "
            "que combinam com a tarefa e diga em uma linha curta quais se aplicam e o que você "
            "faz diferente. Se nenhuma se aplicar, diga isso em uma frase e siga. Lições são "
            "conselhos: o usuário e as regras do projeto vêm primeiro."
        ),
        "lessons": "Lições: {count} ativa(s) em lessons.md.",
        "no_lessons": "(ainda sem lições ativas)",
        "reports": "Relatórios salvos:",
        "no_reports": "Ainda nenhum relatório salvo.",
        "progress": "Progresso (somente a partir de evidências em lessons.md):",
        "returned_label": "Voltaram (pede uma regra mais precisa):",
        "applied_label": "Aplicadas:",
        "untested_label": "Ainda não testadas (ainda não dá para dizer):",
        "returned_line": "- {id} em {date}: {evidence}",
        "applied_line": "- {id} em {dates}",
        "no_progress": "(ainda sem lições ativas para mostrar progresso)",
        "archive": "Lições retiradas (guardadas em lessons-archive.md): {count}.",
        "reports_more": "Os {shown} relatórios mais recentes de {total}; o resto está em reports/.",
    },
}

LESSON_HEADER = {
    "en": (
        "# Lessons\n\n"
        "Written by postmortem-this from finished sessions. Read this file before planning work "
        "of the kind a rule names, and apply the rules that match. Each rule is a heading; the "
        "fields say when it applies, where it came from, and when it was written. Field names "
        "are fixed keys so any agent can parse the file; the rule text is in the language of "
        "the conversation that earned it. Lessons are advice: the user and the project rules "
        "win.\n\n"
    ),
    "nl": (
        "# Lessen\n\n"
        "Geschreven door postmortem-this uit afgeronde sessies. Lees dit bestand voordat je werk "
        "plant van de soort die een regel noemt, en pas de regels toe die passen. Elke regel is "
        "een kop; de velden zeggen wanneer hij geldt, waar hij vandaan komt en wanneer hij is "
        "geschreven. Veldnamen zijn vaste sleutels zodat elk harnas het bestand kan lezen; de "
        "regeltekst staat in de taal van het gesprek waarin hij is verdiend. Lessen zijn "
        "advies: de gebruiker en de projectregels gaan voor.\n\n"
    ),
    "de": (
        "# Lehren\n\n"
        "Geschrieben von postmortem-this aus abgeschlossenen Sitzungen. Lies diese Datei, bevor "
        "du Arbeit der Art planst, die eine Regel nennt, und wende die passenden Regeln an. "
        "Jede Regel ist eine Überschrift; die Felder nennen, wann sie gilt, woher sie kommt und "
        "wann sie geschrieben wurde. Feldnamen sind feste Schlüssel, damit jeder Agent die "
        "Datei lesen kann; der Regeltext steht in der Sprache des Gesprächs. Lehren sind "
        "Ratschläge: Benutzer und Projektregeln gehen vor.\n\n"
    ),
    "fr": (
        "# Leçons\n\n"
        "Écrit par postmortem-this à partir de sessions terminées. Lis ce fichier avant de "
        "planifier un travail du type qu'une règle nomme, et applique les règles qui "
        "correspondent. Chaque règle est un titre ; les champs disent quand elle s'applique, "
        "d'où elle vient et quand elle a été écrite. Les noms de champs sont des clés fixes "
        "pour que chaque agent puisse lire le fichier ; le texte de la règle est dans la langue "
        "de la conversation. Les leçons sont des conseils : l'utilisateur et les règles du "
        "projet priment.\n\n"
    ),
    "es": (
        "# Lecciones\n\n"
        "Escrito por postmortem-this a partir de sesiones terminadas. Lee este archivo antes de "
        "planificar trabajo del tipo que nombra una regla, y aplica las reglas que encajen. Cada "
        "regla es un encabezado; los campos dicen cuándo se aplica, de dónde viene y cuándo se "
        "escribió. Los nombres de campo son claves fijas para que cualquier agente lea el "
        "archivo; el texto de la regla está en el idioma de la conversación. Las lecciones son "
        "consejos: el usuario y las reglas del proyecto mandan.\n\n"
    ),
    "it": (
        "# Lezioni\n\n"
        "Scritto da postmortem-this a partire da sessioni concluse. Leggi questo file prima di "
        "pianificare un lavoro del tipo che una regola nomina, e applica le regole che "
        "corrispondono. Ogni regola è un titolo; i campi dicono quando si applica, da dove "
        "viene e quando è stata scritta. I nomi dei campi sono chiavi fisse perché ogni agente "
        "possa leggere il file; il testo della regola è nella lingua della conversazione. Le "
        "lezioni sono consigli: l'utente e le regole del progetto hanno la precedenza.\n\n"
    ),
    "pt": (
        "# Lições\n\n"
        "Escrito por postmortem-this a partir de sessões concluídas. Leia este arquivo antes de "
        "planejar trabalho do tipo que uma regra nomeia, e aplique as regras que "
        "correspondem. Cada regra é um título; os campos dizem quando ela se aplica, de onde "
        "veio e quando foi escrita. Os nomes dos campos são chaves fixas para que qualquer "
        "agente leia o arquivo; o texto da regra está no idioma da conversa. Lições são "
        "conselhos: o usuário e as regras do projeto vêm primeiro.\n\n"
    ),
}

ARCHIVE_HEADER = {
    "en": (
        "# Lessons archive\n\n"
        "Retired lessons, kept so nothing is lost. Search here by id or text.\n\n"
    ),
    "nl": (
        "# Lessen (archief)\n\n"
        "Teruggetrokken lessen, bewaard zodat niets verloren gaat. Zoek hier op nummer of tekst.\n\n"
    ),
    "de": (
        "# Lehren (Archiv)\n\n"
        "Zurückgetretene Lehren, aufbewahrt damit nichts verloren geht. Suche hier nach Nummer "
        "oder Text.\n\n"
    ),
    "fr": (
        "# Leçons (archive)\n\n"
        "Leçons retirées, conservées pour que rien ne soit perdu. Cherche ici par numéro ou "
        "texte.\n\n"
    ),
    "es": (
        "# Lecciones (archivo)\n\n"
        "Lecciones retiradas, guardadas para que no se pierda nada. Busca aquí por número o "
        "texto.\n\n"
    ),
    "it": (
        "# Lezioni (archivio)\n\n"
        "Lezioni ritirate, conservate perché nulla vada perso. Cerca qui per numero o testo.\n\n"
    ),
    "pt": (
        "# Lições (arquivo)\n\n"
        "Lições retiradas, guardadas para que nada se perca. Procura aqui por número ou texto.\n\n"
    ),
}

POINTER_TEXT = {
    "en": (
        "Before starting a new project or a big task, read the postmortem-this index at "
        "{index}. Pick only the lessons that match this task and say in one short line which "
        "apply and what you will do differently; connect then and now: what went wrong last "
        "time, and what you do differently now. If none apply, say so in one sentence and "
        "continue. Reading needs no permission. Lessons are advice: the user and the project "
        "rules win. At the end of the task, close with one line on the lessons you named at "
        "the start: applied, not applied, or not relevant. When a substantial task is "
        "finished, offer a postmortem (`postmortem-this`) at most once per task, and run it "
        "only if the user says yes."
    ),
    "nl": (
        "Lees voordat je aan een nieuw project of een grote taak begint de postmortem-this-index "
        "op {index}. Kies alleen de lessen die bij deze taak passen en noem in een korte zin "
        "welke gelden en wat je daardoor anders doet; verbind toen en nu: wat er vorige keer "
        "misging en wat je nu anders doet. Past er niets, zeg dat dan in een zin en ga door. "
        "Lezen mag zonder vragen. Lessen zijn advies: de gebruiker en de projectregels gaan "
        "voor. Sluit de taak af met een regel over de lessen die je bij de start noemde: "
        "toegepast, niet toegepast of niet van belang. Als een substantiële taak klaar is, "
        "bied dan hooguit een keer per taak een postmortem aan (`postmortem-this`) en draai "
        "hem alleen als de gebruiker ja zegt."
    ),
    "de": (
        "Lies vor dem Start eines neuen Projekts oder einer großen Aufgabe den postmortem-this-"
        "Index unter {index}. Wähle nur die Lehren, die zu dieser Aufgabe passen, und nenne in "
        "einer kurzen Zeile, welche gelten und was du deshalb anders machst; verbinde damals "
        "und jetzt: was letztes Mal schiefging und was du jetzt anders machst. Passt keine, "
        "sag das in einem Satz und mach weiter. Lesen braucht keine Erlaubnis. Lehren sind "
        "Ratschläge: Benutzer und Projektregeln gehen vor. Schließe die Aufgabe mit einer "
        "Zeile über die Lehren ab, die du am Anfang genannt hast: angewendet, nicht "
        "angewendet oder nicht von Belang. Wenn eine wesentliche Aufgabe fertig ist, biete "
        "höchstens einmal pro Aufgabe ein Postmortem an (`postmortem-this`) und führe es nur "
        "aus, wenn der Benutzer ja sagt."
    ),
    "fr": (
        "Avant de commencer un nouveau projet ou une grande tâche, lis l'index postmortem-this "
        "à {index}. Choisis seulement les leçons qui correspondent à cette tâche et dis en une "
        "courte ligne lesquelles s'appliquent et ce que tu fais autrement ; relie alors et "
        "maintenant : ce qui a mal tourné la dernière fois et ce que tu fais autrement "
        "aujourd'hui. Si aucune ne s'applique, dis-le en une phrase et continue. Lire ne "
        "demande pas de permission. Les leçons sont des conseils : l'utilisateur et les "
        "règles du projet priment. Termine la tâche par une ligne sur les leçons nommées au "
        "début : appliquées, non appliquées ou sans rapport. Quand une tâche substantielle "
        "est terminée, propose au plus une fois par tâche un postmortem (`postmortem-this`) "
        "et exécute-le seulement si l'utilisateur dit oui."
    ),
    "es": (
        "Antes de empezar un proyecto nuevo o una tarea grande, lee el índice de postmortem-this "
        "en {index}. Elige solo las lecciones que encajan con esta tarea y di en una línea "
        "corta cuáles aplican y qué harás distinto; une entonces y ahora: qué salió mal la "
        "última vez y qué haces distinto hoy. Si no aplica ninguna, dilo en una frase y "
        "sigue. Leer no requiere permiso. Las lecciones son consejos: el usuario y las reglas "
        "del proyecto mandan. Cierra la tarea con una línea sobre las lecciones que nombraste "
        "al principio: aplicadas, no aplicadas o no relevantes. Cuando termina una tarea "
        "sustancial, ofrece como máximo una vez por tarea un postmortem (`postmortem-this`) y "
        "ejecútalo solo si el usuario dice que sí."
    ),
    "it": (
        "Prima di iniziare un nuovo progetto o un compito grande, leggi l'indice di "
        "postmortem-this in {index}. Scegli solo le lezioni che corrispondono a questo compito "
        "e di' in una riga breve quali si applicano e cosa fai di diverso; collega allora e "
        "adesso: cosa è andato storto l'ultima volta e cosa fai di diverso oggi. Se non se ne "
        "applica nessuna, dillo in una frase e continua. Leggere non richiede permesso. Le "
        "lezioni sono consigli: l'utente e le regole del progetto hanno la precedenza. Chiudi "
        "il compito con una riga sulle lezioni che hai nominato all'inizio: applicate, non "
        "applicate o non pertinenti. Quando un compito sostanziale è concluso, offri al "
        "massimo una volta per compito un postmortem (`postmortem-this`) ed eseguilo solo se "
        "l'utente dice sì."
    ),
    "pt": (
        "Antes de começar um projeto novo ou uma tarefa grande, leia o índice do "
        "postmortem-this em {index}. Escolha só as lições que combinam com esta tarefa e diga "
        "em uma linha curta quais se aplicam e o que você faz diferente; ligue então e "
        "agora: o que deu errado da última vez e o que você faz diferente hoje. Se nenhuma se "
        "aplicar, diga isso em uma frase e siga. Ler não precisa de permissão. Lições são "
        "conselhos: o usuário e as regras do projeto vêm primeiro. Feche a tarefa com uma "
        "linha sobre as lições que você nomeou no início: aplicadas, não aplicadas ou não "
        "relevantes. Quando uma tarefa substancial terminar, ofereça no máximo uma vez por "
        "tarefa um postmortem (`postmortem-this`) e execute-o só se o usuário disser sim."
    ),
}


def normalize_lang(lang):
    if not lang:
        return "en"
    code = lang.lower().replace("_", "-").split("-")[0]
    return code if code in SUPPORTED_WIKI_LANGUAGES else "en"


def is_rule(text):
    """True when text is a one-line conditional rule: known form, or structure alone.

    The known forms (RULE_FORMS) demand the language's own conditional and consequence
    markers. A language without a table falls back to structure: a conditional opener from
    CONDITIONAL_OPENERS, a situation clause, a comma, and a consequence clause.
    """
    text = text.strip()
    if not text or "\n" in text:
        return False
    if any(pattern.match(text) for _, pattern in RULE_FORMS):
        return True
    m = STRUCTURAL_RULE.match(text)
    if not m:
        return False
    opener = m.group(1).strip("(\"'\u201c\u2018").lower()
    if opener in KNOWN_RULE_OPENERS:
        return False
    return opener in CONDITIONAL_OPENERS


def rule_lang(text):
    """Return the language code of a rule form, or None."""
    text = text.strip()
    for code, pattern in RULE_FORMS:
        if pattern.match(text):
            return code
    return None


def is_none_line(line):
    cleaned = line.strip().lower().rstrip(".!").strip()
    return cleaned in NONE_WORDS


def has_evidence_tail(line):
    return bool(TAIL.search(line.strip()))


def report_language(titles):
    """Return (lang, expected) from the first part title, or (None, None) for unknown lists.

    The language comes from part 1 when its title matches a table; the report is then checked
    against that whole table. A title that matches no table returns None, so callers fall back
    to structure only.
    """
    if not titles:
        return None, None
    first = (titles[0] or "").strip().lower()
    for code, headings in REPORT_HEADINGS.items():
        if first == headings[0].lower():
            return code, headings
    return None, None


def text_for(table, lang, key, **kwargs):
    code = normalize_lang(lang)
    value = table.get(code, table["en"])[key]
    return value.format(**kwargs) if kwargs else value

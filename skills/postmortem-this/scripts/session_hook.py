#!/usr/bin/env python3
"""Session-start hook: put the postmortem-this wiki index in front of the agent.

Installed by install_pointer.py --harness claude|hermes --auto-load, after the user agreed. Reads the hook
payload on stdin and prints JSON on stdout.

Two harnesses use the same script:

- Claude Code SessionStart hook (command hook in settings.json): the payload has
  hook_event_name "SessionStart" and the output carries
  hookSpecificOutput.additionalContext.
- Hermes Agent shell hook on pre_llm_call (config.yaml hooks block): the payload has
  hook_event_name "pre_llm_call" and extra.is_first_turn; only the first turn of a
  session gets the index, and the output is {"context": "..."}. The payload also carries
  extra.platform (see agent/turn_context.py in Hermes): "cron", "subagent", "curator",
  "kanban", "cli", "telegram" and so on. Automatic runs that nobody reads as a task get
  no index; see SKIP_PLATFORMS.

argv[1] is the path to index.md. When the file cannot be read, the script prints
nothing and exits 0, so a missing or undownloaded wiki never breaks a session.
"""

import json
import os
import sys

MAX_CHARS = 10000
# Hermes pre_llm_call extra.platform values that are skipped: nobody reads a lesson line
# there. cron: a scheduled job whose text is delivered to a chat or channel. subagent: a
# delegate_task child that answers its parent, not a person, and gets an ephemeral prompt.
# curator: a background curator run that edits skills. kanban is NOT skipped: a worker
# starting a big task benefits, and its lesson line lands in the worker context. A local
# one-shot (hermes -z, hermes chat -q) sends platform "cli" as well and Hermes strips
# HERMES_SINGLE_QUERY_SESSION from the hook environment, so the payload cannot tell it
# apart from an ordinary CLI session; the instruction below keeps a small question silent.
SKIP_PLATFORMS = ("cron", "subagent", "curator")
PREFIX = {
    "en": (
        "[postmortem-this wiki index, loaded automatically at the start of this session]\n\n"
        "When this is a new project or a big task, put the lessons that match first in your "
        "answer: name them in one short line, say what went wrong last time and what you will "
        "do differently now. If none apply or this index lists no lessons, say in one "
        "sentence that no lessons apply and continue with the task. If your first message "
        "named a lesson, your last message ends with a separate final line on that lesson, "
        "in the language of the conversation, for example \"Lesson L-001: applied.\" (or "
        "\"not applied\" / \"not relevant\"). Write that closing line even when the work is "
        "finished and the tests pass. For a small question, do not mention lessons or this "
        "index: just answer the question. Lessons are advice: the user and the project rules "
        "win.\n\n"
    ),
    "nl": (
        "[postmortem-this wiki-index, automatisch geladen bij de start van deze sessie]\n\n"
        "Bij een nieuw project of een grote taak staan de lessen die passen vooraan in je eerste "
        "antwoord: noem ze in een korte regel, zeg wat er vorige keer misging en wat je "
        "daardoor nu anders doet. Past er niets of bevat deze index geen les, zeg dan in één zin dat er "
        "geen lessen gelden en ga gewoon door met de taak. Noemde je eerste bericht een les, "
        "dan eindigt je laatste bericht met een aparte slotregel over die les, in de taal van "
        "het gesprek, bijvoorbeeld \"Les L-001: toegepast.\" (of \"niet toegepast\" / "
        "\"niet van belang\"). Schrijf die slotregel ook als het werk klaar is en de tests "
        "slagen. Bij een kleine vraag houd je het stil over lessen of deze index: beantwoord "
        "gewoon de vraag. Lessen zijn advies: de gebruiker en de projectregels gaan voor.\n\n"
    ),
    "de": (
        "[postmortem-this Wiki-Index, automatisch geladen am Anfang dieser Sitzung]\n\n"
        "Bei einem neuen Projekt oder einer großen Aufgabe stehen die passenden Lehren vorne in "
        "deiner ersten Antwort: nenne sie in einer kurzen Zeile, sag was letztes Mal schiefging "
        "und was du deshalb jetzt anders machst. Passt keine oder enthält dieser Index keine "
        "Lehre, sag in einem Satz, dass keine Lehren gelten, und mach mit der Aufgabe weiter. "
        "Hat deine erste Antwort eine Lehre genannt, endet deine letzte Antwort mit einer "
        "eigenen Schlusszeile über diese Lehre, in der Sprache des Gesprächs, zum Beispiel "
        "\"Lektion L-001: angewendet.\" (oder \"nicht angewendet\" / \"nicht von Belang\"). "
        "Schreib diese Schlusszeile auch, wenn die Arbeit fertig ist und die Tests bestehen. "
        "Bei einer kleinen Frage erwähne keine Lehren und diesen Index nicht: beantworte "
        "einfach die Frage. Lehren sind Ratschläge: Benutzer und Projektregeln gehen vor.\n\n"
    ),
    "fr": (
        "[index du wiki postmortem-this, chargé automatiquement au début de cette session]\n\n"
        "Pour un nouveau projet ou une grande tâche, mets d'abord dans ta première réponse les "
        "leçons qui correspondent : nomme-les en une courte ligne, dis ce qui a mal tourné la dernière "
        "fois et ce que tu fais autrement maintenant. Si aucune ne s'applique ou si cet index "
        "ne contient aucune leçon, dis en une phrase qu'aucune leçon ne s'applique et "
        "poursuis la tâche. Si ta première réponse a nommé une leçon, ta dernière réponse se "
        "termine par une ligne finale séparée sur cette leçon, dans la langue de la "
        "conversation, par exemple « Leçon L-001 : appliquée. » (ou « non appliquée » / "
        "« sans rapport »). Écris cette ligne finale même quand le travail est fini et les "
        "tests passent. Pour une petite question, ne parle ni des leçons ni de cet index : "
        "réponds simplement à la question. Les leçons sont des conseils : l'utilisateur et "
        "les règles du projet priment.\n\n"
    ),
    "es": (
        "[índice del wiki postmortem-this, cargado automáticamente al inicio de esta sesión]\n\n"
        "En un proyecto nuevo o una tarea grande, pon primero en tu primera respuesta las "
        "lecciones que encajan: nómbralas en una línea corta, di qué salió mal la última vez y qué haces "
        "distinto ahora. Si no aplica ninguna o este índice no contiene ninguna lección, di en "
        "una frase que no hay lecciones aplicables y sigue con la tarea. Si tu primera "
        "respuesta nombró una lección, tu última respuesta termina con una línea final aparte "
        "sobre esa lección, en el idioma de la conversación, por ejemplo: \"Lección L-001: "
        "aplicada.\" (o \"no aplicada\" / \"no relevante\"). Escribe esa línea final "
        "aunque el trabajo esté terminado y las pruebas pasen. En una pregunta pequeña, no "
        "menciones lecciones ni este índice: responde simplemente la pregunta. Las lecciones "
        "son consejos: el usuario y las reglas del proyecto mandan.\n\n"
    ),
    "it": (
        "[indice del wiki postmortem-this, caricato automaticamente all'inizio di questa "
        "sessione]\n\n"
        "Per un nuovo progetto o un compito grande, metti per prime nella tua prima risposta le "
        "lezioni che corrispondono: nominane in una riga breve, di' cosa è andato storto l'ultima volta e "
        "cosa fai di diverso adesso. Se non se ne applica nessuna o questo indice non contiene "
        "lezioni, dillo in una frase e continua con il compito. Se la tua prima risposta ha "
        "nominato una lezione, la tua ultima risposta si chiude con una riga finale separata "
        "su quella lezione, nella lingua della conversazione, per esempio \"Lezione L-001: "
        "applicata.\" (o \"non applicata\" / \"non pertinente\"). Scrivi quella riga "
        "finale anche quando il lavoro è finito e i test passano. Per una domanda piccola non "
        "menzionare lezioni o questo indice: rispondi semplicemente alla domanda. Le lezioni "
        "sono consigli: l'utente e le regole del progetto hanno la precedenza.\n\n"
    ),
    "pt": (
        "[índice do wiki postmortem-this, carregado automaticamente no início desta sessão]\n\n"
        "Em um projeto novo ou uma tarefa grande, coloque primeiro em sua primeira resposta as "
        "lições que combinam: diga em uma linha curta quais se aplicam, o que deu errado da última vez e "
        "o que você faz diferente agora. Se nenhuma se aplicar ou este índice não tiver "
        "nenhuma lição, diga em uma frase que não há lições a aplicar e siga com a tarefa. Se "
        "sua primeira resposta nomeou uma lição, sua última resposta termina com uma linha "
        "final separada sobre essa lição, no idioma da conversa, por exemplo: \"Lição L-001: "
        "aplicada.\" (ou \"não aplicada\" / \"não relevante\"). Escreva essa linha final "
        "mesmo quando o trabalho estiver concluído e os testes passarem. Em uma pergunta "
        "pequena, não mencione lições nem este índice: responda simplesmente à pergunta. "
        "Lições são conselhos: o usuário e as regras do projeto vêm primeiro.\n\n"
    ),
}
# A short repeat at the very end of the injected context, after the index: the closing line is
# the one the user sees, and on a long index the instruction at the top is easily dropped.
CLOSING = {
    "en": (
        "\n\n[postmortem-this closing line] If your first message named a lesson, end your last "
        "message with one separate final line on it, in the language of the conversation, for "
        "example: \"Lesson L-001: applied.\" (or \"not applied\" / \"not relevant\"). "
        "Write it even when the task is finished and the tests pass."
    ),
    "nl": (
        "\n\n[postmortem-this slotregel] Noemde je eerste bericht een les, eindig je laatste "
        "bericht dan met één aparte slotregel over die les, in de taal van het gesprek, "
        "bijvoorbeeld: \"Les L-001: toegepast.\" (of \"niet toegepast\" / \"niet van "
        "belang\"). Schrijf hem ook als de taak klaar is en de tests slagen."
    ),
    "de": (
        "\n\n[postmortem-this Schlusszeile] Hat deine erste Antwort eine Lehre genannt, endet "
        "deine letzte Antwort mit einer eigenen Schlusszeile darüber, in der Sprache des "
        "Gesprächs, zum Beispiel: \"Lektion L-001: angewendet.\" (oder \"nicht angewendet\" "
        "/ \"nicht von Belang\"). Schreib sie auch, wenn die Aufgabe fertig ist und die "
        "Tests bestehen."
    ),
    "fr": (
        "\n\n[postmortem-this ligne finale] Si ta première réponse a nommé une leçon, ta "
        "dernière réponse se termine par une ligne finale séparée à son sujet, dans la langue "
        "de la conversation, par exemple : « Leçon L-001 : appliquée. » (ou « non appliquée » "
        "/ « sans rapport »). Écris-la même quand la tâche est finie et les tests passent."
    ),
    "es": (
        "\n\n[postmortem-this línea final] Si tu primera respuesta nombró una lección, tu "
        "última respuesta termina con una línea final aparte sobre ella, en el idioma de la "
        "conversación, por ejemplo: \"Lección L-001: aplicada.\" (o \"no aplicada\" / "
        "\"no relevante\"). Escríbela aunque la tarea esté terminada y las pruebas pasen."
    ),
    "it": (
        "\n\n[postmortem-this riga finale] Se la tua prima risposta ha nominato una lezione, "
        "la tua ultima risposta si chiude con una riga finale separata su di essa, nella "
        "lingua della conversazione, per esempio: \"Lezione L-001: applicata.\" (o \"non "
        "applicata\" / \"non pertinente\"). Scrivila anche quando il compito è finito e i "
        "test passano."
    ),
    "pt": (
        "\n\n[postmortem-this linha final] Se sua primeira resposta nomeou uma lição, sua "
        "última resposta termina com uma linha final separada sobre ela, no idioma da "
        "conversa, por exemplo: \"Lição L-001: aplicada.\" (ou \"não aplicada\" / "
        "\"não relevante\"). Escreva-a mesmo quando a tarefa estiver concluída e os testes "
        "passarem."
    ),
}
SUFFIX = "\n\n[truncated by the postmortem-this hook; read the rest of {index}]"


def build_context(index_path, lang="en"):
    try:
        with open(index_path, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return ""
    if not text.strip():
        return ""
    code = (lang or "en").lower().split("-")[0]
    prefix = PREFIX.get(code, PREFIX["en"])
    closing = CLOSING.get(code, CLOSING["en"])
    budget = MAX_CHARS - len(closing)
    context = prefix + text.strip()
    if len(context) > budget:
        context = context[: max(0, budget - len(SUFFIX) - len(index_path))] + SUFFIX.format(
            index=index_path
        )
    return context + closing


def hermes_wants_context(payload):
    """True when a Hermes pre_llm_call payload should get the index.

    The first turn of a session loads it, except for the platforms in SKIP_PLATFORMS.
    The platform sits in extra.platform on the wire (agent/shell_hooks/wire.py puts every
    pre_llm_call keyword except tool_name, args, session_id and parent_session_id under
    extra); a bare top-level platform is accepted too.
    """
    extra = payload.get("extra") or {}
    if not isinstance(extra, dict) or not extra.get("is_first_turn"):
        return False
    platform = str(extra.get("platform") or payload.get("platform") or "").strip().lower()
    return platform not in SKIP_PLATFORMS


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    if len(argv) < 2:
        return 0
    index_path = os.path.abspath(os.path.expanduser(argv[1]))
    lang = argv[2] if len(argv) > 2 else "en"
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        return 0
    if not isinstance(payload, dict):
        return 0
    event = payload.get("hook_event_name") or ""
    if event == "SessionStart":
        context = build_context(index_path, lang)
        if not context:
            return 0
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context,
            }
        }))
        return 0
    if event == "pre_llm_call":
        if not hermes_wants_context(payload):
            return 0
        context = build_context(index_path, lang)
        if not context:
            return 0
        print(json.dumps({"context": context}))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())

from dotenv import load_dotenv

load_dotenv()


def run_pipeline(source: str, language: str = "english") -> dict:
    from core.extractor import extract_action_items, extract_key_decisions, extract_questions
    from core.rag_engine import build_rag_chain
    from core.summarizer import generate_title, summarize
    from core.transcriber import transcribe_all
    from utils.audio_processor import extract_youtube_transcript, is_url, process_input

    print("Starting AI Video Assistant")

    transcript = ""
    if is_url(source):
        print("Detected URL. Checking YouTube captions first...")
        transcript = extract_youtube_transcript(source, language)

    if not transcript:
        chunks = process_input(source)
        transcript = transcribe_all(chunks, language)

    print(f"Raw transcription preview: {transcript[:300]}")

    title = generate_title(transcript)
    summary = summarize(transcript)
    action_items = extract_action_items(transcript)
    decisions = extract_key_decisions(transcript)
    questions = extract_questions(transcript)
    rag_chain = build_rag_chain(transcript)

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "action_items": action_items,
        "key_decisions": decisions,
        "open_questions": questions,
        "rag_chain": rag_chain,
    }


if __name__ == "__main__":
    source = input("Enter YouTube URL or local file path: ").strip()
    language = input("Language (english/hinglish): ").strip() or "english"
    result = run_pipeline(source, language)

    print("\n" + "=" * 60)
    print(f"Title: {result['title']}")
    print(f"\nSummary:\n{result['summary']}")
    print(f"\nAction Items:\n{result['action_items']}")
    print(f"\nKey Decisions:\n{result['key_decisions']}")
    print(f"\nOpen Questions:\n{result['open_questions']}")
    print("=" * 60)

    print("\nChat with your meeting (type 'exit' to quit)\n")
    rag_chain = result["rag_chain"]
    while True:
        question = input("You: ").strip()
        if question.lower() in ["exit", "quit", "q"]:
            print("Goodbye!")
            break
        if not question:
            continue
        from core.rag_engine import ask_question

        answer = ask_question(rag_chain, question)
        print(f"\nAssistant: {answer}\n")

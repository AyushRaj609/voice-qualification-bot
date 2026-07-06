"""
Test suite for the LangGraph-based Voice Screening Assistant.
Tests the conversational flow, guardrails, and structured JSON outputs.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from app.engine.conversation import ConversationEngine

def test_successful_qualifier_flow():
    print("\nTesting Successful Lead Qualifier Flow (all positive answers)...")
    session, polished_text, audio_payload = ConversationEngine.start_session("lead_qualifier")
    assert session.current_state == "QUESTION"
    assert len(session.chat_history) > 0
    assert polished_text and len(polished_text) > 0
    print(f"  Greeting: {polished_text[:80]}...")

    # Answer Q1 positively
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Yes, I own my home")
    print(f"  Q1 reply: {polished_text[:80]}...")
    
    # Answer Q2 positively
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Yes, my budget is about $25,000")
    print(f"  Q2 reply: {polished_text[:80]}...")
    
    # Answer Q3 positively
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Yes, planning to start next month")
    print(f"  Q3 reply: {polished_text[:80]}...")

    assert session.current_state == "END"
    assert session.result is not None
    print(f"  Result: {session.result}")
    print("Successful Lead Qualifier Flow passed!")

def test_disqualification_flow():
    print("\nTesting Disqualification Flow (negative answer to Q1)...")
    session, polished_text, audio_payload = ConversationEngine.start_session("lead_qualifier")
    
    # Answer Q1 negatively
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(
        session, "No, I rent my apartment"
    )
    print(f"  Disqualification reply: {polished_text[:80]}...")
    
    assert session.current_state == "END"
    assert session.result is not None
    print(f"  Result: {session.result}")
    print("Disqualification Flow passed!")

def test_guardrails_flow():
    print("\nTesting Guardrails Intercept Flow...")
    session, polished_text, audio_payload = ConversationEngine.start_session("lead_qualifier")
    
    # Send unrelated input
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Tell me a joke")
    assert session.current_state == "QUESTION"
    assert session.invalid_attempts == 1
    assert "qualification process" in polished_text.lower() or "continue" in polished_text.lower()
    print(f"  Guardrail response: {polished_text[:80]}...")
    
    # Send another unrelated input
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Who is the Prime Minister?")
    assert session.current_state == "QUESTION"
    assert session.invalid_attempts == 2
    print(f"  Guardrail response 2: {polished_text[:80]}...")
    
    # Send third unrelated input -> validation limit reached
    session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(session, "Write python code")
    assert session.current_state == "END"
    assert session.result == "Failed Validation"
    print(f"  Limit reached: {polished_text[:80]}...")
    print("Guardrails Flow passed!")

if __name__ == "__main__":
    print("=" * 60)
    print("Running LangGraph Voice Assistant Test Suite")
    print("=" * 60)
    
    test_successful_qualifier_flow()
    test_disqualification_flow()
    test_guardrails_flow()
    
    print("\n" + "=" * 60)
    print("All unit tests passed successfully!")
    print("=" * 60)

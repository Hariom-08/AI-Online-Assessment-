"""
Enhanced LangGraph workflow for the dynamic AI interview platform.

This graph implements:
1. Dynamic question generation based on role and difficulty
2. Multi-turn answer evaluation (technical + behavioural)
3. Context-aware follow-up question generation
4. Dynamic difficulty adjustment
5. Interview flow control

Workflow:
  START
    ↓
  route_action (branch based on state)
    ├─→ generate_question
    │    └─→ END (question ready for candidate)
    │
    ├─→ evaluate_answer
    │    ├─→ assess_behaviour
    │    ├─→ generate_followup
    │    ├─→ update_history
    │    ├─→ adjust_difficulty
    │    └─→ check_completion
    │         └─→ (continue OR end)
"""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from ai.agents import InterviewAgents
from ai.state import InterviewState


def create_interview_graph():
    """
    Build the comprehensive interview graph with dynamic question generation,
    evaluation, follow-ups, and adaptive difficulty.
    """
    agents = InterviewAgents()
    workflow = StateGraph(InterviewState)

    # Node 1: Route - determine next action
    def route_action(state: InterviewState) -> dict:
        """
        Route to appropriate action based on current state.
        If candidate answered, evaluate. Otherwise, generate question.
        """
        if state.get("candidate_answer"):
            return {"next_action": "evaluate_answer"}
        return {"next_action": "generate_question"}

    # Node 2: Generate Question
    def generate_question(state: InterviewState) -> dict:
        """Generate the next interview question dynamically using Gemini."""
        result = agents.question_generator(state)
        return {
            "current_question": result.get("current_question", ""),
            "follow_up_question": "",
            "should_ask_followup": False,
        }

    # Node 3: Evaluate Answer - Technical
    def evaluate_answer(state: InterviewState) -> dict:
        """Evaluate technical accuracy, depth, and relevance of the answer."""
        result = agents.answer_evaluator(state)
        return {
            "score": result.get("score", 0),
            "feedback": result.get("feedback", ""),
        }

    # Node 4: Assess Behaviour
    def assess_behaviour(state: InterviewState) -> dict:
        """Analyze communication style, confidence, and structure."""
        result = agents.behaviour_analyzer(state)
        return {
            "behaviour_score": result.get("behaviour_score", 0),
            "behaviour_feedback": result.get("behaviour_feedback", ""),
        }

    # Node 5: Generate Follow-up Question
    def generate_followup(state: InterviewState) -> dict:
        """
        Generate contextual follow-up question if the answer quality warrants it.
        Only generates for good answers (score >= 5).
        """
        result = agents.follow_up_generator(state)
        return {
            "follow_up_question": result.get("follow_up_question", ""),
            "should_ask_followup": result.get("should_ask_followup", False),
        }

    # Node 6: Update Interview History
    def update_history(state: InterviewState) -> dict:
        """
        Record the completed Q&A exchange in interview history.
        Resets answer for next question.
        """
        history = list(state.get("interview_history", []))
        turn = {
            "question": state.get("current_question", ""),
            "answer": state.get("candidate_answer", ""),
            "score": state.get("score", 0),
            "behaviour_score": state.get("behaviour_score", 0),
            "difficulty_level": state.get("difficulty_level", 1),
            "feedback": state.get("feedback", ""),
            "behaviour_feedback": state.get("behaviour_feedback", ""),
            "follow_up_question": state.get("follow_up_question", ""),
            "follow_up_answer": state.get("follow_up_answer", ""),
        }
        history.append(turn)
        
        return {
            "interview_history": history,
            "question_index": len(history),
            "candidate_answer": "",  # Reset for next question
            "follow_up_answer": "",
        }

    # Node 7: Adjust Difficulty
    def adjust_difficulty(state: InterviewState) -> dict:
        """
        Dynamically adjust difficulty level based on performance metrics.
        Considers both technical and behavioural scores.
        """
        result = agents.difficulty_controller(state)
        return {
            "difficulty_level": result.get("difficulty_level", 1),
        }

    # Node 8: Check Interview Completion
    def check_completion(state: InterviewState) -> dict:
        """
        Determine if interview should continue or end.
        Checks max questions reached or explicit exit signals.
        """
        result = agents.interview_controller(state)
        return {
            "interview_completed": result.get("interview_completed", False),
            "completion_reason": result.get("completion_reason", ""),
        }

    # Add all nodes to the workflow
    workflow.add_node("route_action", route_action)
    workflow.add_node("generate_question", generate_question)
    workflow.add_node("evaluate_answer", evaluate_answer)
    workflow.add_node("assess_behaviour", assess_behaviour)
    workflow.add_node("generate_followup", generate_followup)
    workflow.add_node("update_history", update_history)
    workflow.add_node("adjust_difficulty", adjust_difficulty)
    workflow.add_node("check_completion", check_completion)

    # Set entry point
    workflow.set_entry_point("route_action")

    # Define edges and conditional routing
    workflow.add_conditional_edges(
        "route_action",
        lambda state: state.get("next_action", "generate_question"),
        {
            "generate_question": "generate_question",
            "evaluate_answer": "evaluate_answer",
        },
    )

    # Generate question leads directly to END (waiting for candidate input)
    workflow.add_edge("generate_question", END)

    # Evaluation flow: Tech evaluation → Behaviour → Follow-up → History
    workflow.add_edge("evaluate_answer", "assess_behaviour")
    workflow.add_edge("assess_behaviour", "generate_followup")
    workflow.add_edge("generate_followup", "update_history")

    # After history update: adjust difficulty → check completion
    workflow.add_edge("update_history", "adjust_difficulty")
    workflow.add_edge("adjust_difficulty", "check_completion")

    # Completion check: continue or end
    workflow.add_conditional_edges(
        "check_completion",
        lambda state: "end" if state.get("interview_completed") else "generate_question",
        {
            "generate_question": "generate_question",
            "end": END,
        },
    )

    return workflow.compile()


def create_interview_graph_with_followup():
    """
    Alternative graph variant that prompts for follow-up answers.
    Use this if you want to handle follow-up answers as separate interactions.
    """
    agents = InterviewAgents()
    workflow = StateGraph(InterviewState)

    def route_action(state: InterviewState) -> dict:
        """Route based on whether we're getting initial answer or follow-up."""
        if state.get("follow_up_answer") and state.get("should_ask_followup"):
            return {"next_action": "evaluate_followup"}
        elif state.get("candidate_answer"):
            return {"next_action": "evaluate_answer"}
        return {"next_action": "generate_question"}

    def generate_question(state: InterviewState) -> dict:
        result = agents.question_generator(state)
        return {"current_question": result.get("current_question", "")}

    def evaluate_answer(state: InterviewState) -> dict:
        result = agents.answer_evaluator(state)
        followup = agents.follow_up_generator(state)
        return {
            "score": result.get("score", 0),
            "feedback": result.get("feedback", ""),
            "follow_up_question": followup.get("follow_up_question", ""),
            "should_ask_followup": followup.get("should_ask_followup", False),
        }

    def assess_behaviour(state: InterviewState) -> dict:
        result = agents.behaviour_analyzer(state)
        return {
            "behaviour_score": result.get("behaviour_score", 0),
            "behaviour_feedback": result.get("behaviour_feedback", ""),
        }

    def evaluate_followup(state: InterviewState) -> dict:
        """Evaluate the follow-up answer separately."""
        # Temporarily set candidate_answer to follow_up_answer for evaluation
        state_copy = dict(state)
        state_copy["candidate_answer"] = state.get("follow_up_answer", "")
        result = agents.answer_evaluator(state_copy)
        return {
            "follow_up_score": result.get("score", 0),
        }

    def update_history_with_followup(state: InterviewState) -> dict:
        history = list(state.get("interview_history", []))
        turn = {
            "question": state.get("current_question", ""),
            "answer": state.get("candidate_answer", ""),
            "score": state.get("score", 0),
            "behaviour_score": state.get("behaviour_score", 0),
            "difficulty_level": state.get("difficulty_level", 1),
            "feedback": state.get("feedback", ""),
            "behaviour_feedback": state.get("behaviour_feedback", ""),
            "follow_up_question": state.get("follow_up_question", ""),
            "follow_up_answer": state.get("follow_up_answer", ""),
            "follow_up_score": state.get("follow_up_score", 0),
        }
        history.append(turn)
        return {
            "interview_history": history,
            "question_index": len(history),
            "candidate_answer": "",
            "follow_up_answer": "",
        }

    def adjust_difficulty(state: InterviewState) -> dict:
        result = agents.difficulty_controller(state)
        return {"difficulty_level": result.get("difficulty_level", 1)}

    def check_completion(state: InterviewState) -> dict:
        result = agents.interview_controller(state)
        return {
            "interview_completed": result.get("interview_completed", False),
            "completion_reason": result.get("completion_reason", ""),
        }

    # Add nodes
    for node_name, node_func in [
        ("route_action", route_action),
        ("generate_question", generate_question),
        ("evaluate_answer", evaluate_answer),
        ("assess_behaviour", assess_behaviour),
        ("evaluate_followup", evaluate_followup),
        ("update_history", update_history_with_followup),
        ("adjust_difficulty", adjust_difficulty),
        ("check_completion", check_completion),
    ]:
        workflow.add_node(node_name, node_func)

    # Set entry point
    workflow.set_entry_point("route_action")

    # Routing
    workflow.add_conditional_edges(
        "route_action",
        lambda state: state.get("next_action", "generate_question"),
        {
            "generate_question": "generate_question",
            "evaluate_answer": "evaluate_answer",
            "evaluate_followup": "evaluate_followup",
        },
    )

    workflow.add_edge("generate_question", END)
    workflow.add_edge("evaluate_answer", "assess_behaviour")
    workflow.add_edge("assess_behaviour", "update_history")
    workflow.add_edge("evaluate_followup", "update_history")
    workflow.add_edge("update_history", "adjust_difficulty")
    workflow.add_edge("adjust_difficulty", "check_completion")

    workflow.add_conditional_edges(
        "check_completion",
        lambda state: "end" if state.get("interview_completed") else "generate_question",
        {"generate_question": "generate_question", "end": END},
    )

    return workflow.compile()

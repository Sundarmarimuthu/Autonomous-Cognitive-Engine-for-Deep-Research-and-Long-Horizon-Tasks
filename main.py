import asyncio
import os
import sys
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from deep_research_from_scratch.utils import format_messages

# Load environment variables
load_dotenv()

# Ensure src is in python path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from deep_research_from_scratch.main_graph import agent

async def main():
    print("Initialize Deep Research Agent...")
    print("Type 'exit' or 'quit' to stop.")
    
    # Simple checkpointer in memory for the session
    from langgraph.checkpoint.memory import InMemorySaver
    checkpointer = InMemorySaver()
    # We need to re-compile with checkpointer if we want state persistence across turns
    # But since main_graph.py compiles it without, we might need to re-compile or just use it as is for single-shot.
    # The agent in main_graph is already compiled. 
    # For interactive chat with "interrupts" (like clarification), checkpointer is useful.
    # Let's use the one from main_graph for now, but note it might not have memory if not compiled with one.
    # Actually, main_graph.py compiles it: agent = deep_researcher_builder.compile()
    # Let's assume we run one research task per session for now or just invoke it.
    
    # Since the clarification flow uses "Command" and state updates, it handles multi-turn interaction *within* the graph execution or stops at interrupts?
    # The code in research_agent_scope.py uses `Command(goto="...")` which manages control flow effectively.
    # But for user input (HumanMessage), we typically need a loop if the graph doesn't pause for input.
    # The current graph design: START -> clarify_with_user -> write_research_brief ...
    # 'clarify_with_user' asks a question and returns END if clarification needed?
    # No, look at `research_agent_scope.py`:
    # if need_clarification: goto=END, update messages.
    # This means the graph execution FINISHES when clarification is needed. 
    # So we need a loop here to feed the user's response back in!
    
    thread_id = "cli_session"
    config = {"configurable": {"thread_id": thread_id, "recursion_limit": 50}}
    
    # We need a checkpointer to resume! 
    # The exported `agent` in `main_graph.py` does NOT have a checkpointer.
    # We should probably modify `main_graph.py` or re-compile here.
    # Let's re-build it here optionally or just trust the user will follow the flow.
    # Better: import the builder and compile with checkpointer here.
    
    from deep_research_from_scratch.main_graph import deep_researcher_builder
    
    # Compile with checkpointer for CLI recursion/memory
    cli_agent = deep_researcher_builder.compile(checkpointer=checkpointer)
    
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["exit", "quit"]:
            break
            
        print("\nAgent is working...")
        
        # Stream events or just invoke
        # Using ainvoke to get final state
        try:
            async for event in cli_agent.astream(
                {"messages": [HumanMessage(content=user_input)]}, 
                config=config
            ):
                # Simple progress printing
                if "values" in event:
                    # Print latest message if it's new? 
                    # For now just let it run.
                    pass
                pass
            
            # Get final state to print response
            state = await cli_agent.aget_state(config)
            if state.values and "messages" in state.values:
                last_msg = state.values["messages"][-1]
                print(f"\nAgent: {last_msg.content}")
                
                # Check if we have a final report
                if "final_report" in state.values:
                    print("\n--- Research Complete ---")
                    # Report is likely in the last message or final_report key
                    
        except Exception as e:
            print(f"\nError: {e}")

if __name__ == "__main__":
    asyncio.run(main())

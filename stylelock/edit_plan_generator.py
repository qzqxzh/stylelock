from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from helpers import make_brain

# Used by the pure-design path (re_check.py). The floor-plan path builds its
# instructions in prompts.py, where the writer actually sees the images.

def edit_plan_generator(fails, forbidden_present):
    prompt = ChatPromptTemplate.from_template("Failed checklist items: {fails}. Forbidden present: {forbidden_present}. Write ONE instruction that fixes only the failures above and explicitly states what needs to be preserved. Reply with only the instruction, no preamble. Be specific and concise on details.")
    chain = prompt | make_brain() | StrOutputParser()
    instruction = chain.invoke({"fails": fails, "forbidden_present": forbidden_present})
    return instruction
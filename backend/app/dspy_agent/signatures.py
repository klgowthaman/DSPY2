import dspy
from typing import Optional


class AnswerWithCitations(dspy.Signature):
    """Answer a question about software engineering history using provided context.
    Return a detailed answer, list of citations, and a confidence score (0-100).
    """
    context: str = dspy.InputField(desc="Relevant source documents and knowledge")
    question: str = dspy.InputField(desc="The engineering question to answer")

    answer: str = dspy.OutputField(
        desc="A detailed, accurate answer based on the context"
    )
    citations: str = dspy.OutputField(
        desc="Comma-separated list of source references (e.g. 'PR #893, Jira ORD-214')"
    )
    confidence: str = dspy.OutputField(
        desc="Confidence percentage (0-100) based on how well context supports the answer"
    )


class RetrieveContext(dspy.Signature):
    """Identify what information is needed to answer the question."""
    question: str = dspy.InputField()
    search_query: str = dspy.OutputField(
        desc="An optimized search query to retrieve relevant context"
    )

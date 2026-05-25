from langchain.prompts import PromptTemplate
from langchain_ollama import ChatOllama
from langchain.chains import RetrievalQA
from app.config import settings
from app.services.embedding import embedding_service
from typing import Dict, List
import json

class RAGService:
    def __init__(self):
        """Initialize RAG service with LangChain + Ollama"""
        self.llm = ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            temperature=0.3
        )
    
    async def retrieve_context(self, meeting_id: str, query: str, n_results: int = 5) -> List[str]:
        """
        Retrieve relevant context from ChromaDB for a query
        Using embedding service's semantic search
        """
        try:
            relevant_docs = await embedding_service.search_similar(
                meeting_id=meeting_id,
                query=query,
                n_results=n_results
            )
            return relevant_docs
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return []
    
    async def answer_question(self, meeting_id: str, question: str) -> Dict:
        """
        Answer a question about a meeting using RAG
        Retrieves context from ChromaDB, then generates answer using LLM
        """
        try:
            # Retrieve context
            context_docs = await self.retrieve_context(meeting_id, question, n_results=5)
            
            if not context_docs:
                return {
                    "answer": "I couldn't find relevant information in the meeting to answer this question.",
                    "confidence": 0.0,
                    "sources": []
                }
            
            context_text = "\n".join(context_docs)
            
            # Generate answer using LLM
            prompt = PromptTemplate(
                input_variables=["question", "context"],
                template="""Based on the meeting transcript provided, answer the following question:

Question: {question}

Meeting Transcript:
{context}

Answer:"""
            )
            
            from langchain.chains import LLMChain
            chain = LLMChain(llm=self.llm, prompt=prompt)
            answer = chain.run(question=question, context=context_text)
            
            return {
                "answer": answer.strip(),
                "confidence": 0.85,
                "sources": context_docs[:3],
                "meeting_id": meeting_id
            }
        
        except Exception as e:
            return {
                "answer": f"Error processing question: {str(e)}",
                "confidence": 0.0,
                "sources": [],
                "error": str(e)
            }
    
    async def generate_followup_questions(self, meeting_id: str, summary: str) -> List[str]:
        """
        Generate relevant follow-up questions for a meeting
        """
        try:
            prompt = PromptTemplate(
                input_variables=["summary"],
                template="""Based on the following meeting summary, generate 5 important follow-up questions that participants should address:

Summary: {summary}

Follow-up Questions (one per line):"""
            )
            
            from langchain.chains import LLMChain
            chain = LLMChain(llm=self.llm, prompt=prompt)
            response = chain.run(summary=summary)
            
            questions = [q.strip() for q in response.strip().split('\n') if q.strip()]
            return questions[:5]
        
        except Exception as e:
            print(f"Error generating follow-up questions: {e}")
            return []
    
    async def generate_next_steps(self, meeting_id: str, action_items: List[str]) -> List[Dict]:
        """
        Generate detailed next steps with timelines based on action items
        """
        try:
            action_text = "\n".join(action_items)
            
            prompt = PromptTemplate(
                input_variables=["actions"],
                template="""Based on these action items from a meeting, create a detailed next steps plan with suggested timelines:

Action Items:
{actions}

Format the response as JSON with the following structure:
{{
  "next_steps": [
    {{"step": "description", "owner": "person_name", "timeline": "e.g., 2 days", "priority": "high|medium|low"}},
    ...
  ]
}}

Next Steps Plan:"""
            )
            
            from langchain.chains import LLMChain
            chain = LLMChain(llm=self.llm, prompt=prompt)
            response = chain.run(actions=action_text)
            
            try:
                # Extract JSON from response
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                    return result.get("next_steps", [])
            except:
                pass
            
            return []
        
        except Exception as e:
            print(f"Error generating next steps: {e}")
            return []

# Singleton instance
rag_service = RAGService()

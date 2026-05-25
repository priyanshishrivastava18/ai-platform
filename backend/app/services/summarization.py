from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_ollama import ChatOllama
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from app.config import settings
import json

class SummarizationService:
    def __init__(self):
        self.llm = ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            temperature=0.3
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000,
            chunk_overlap=200
        )
    
    async def summarize_meeting(self, transcript_text: str) -> dict:
        """Generate a comprehensive summary of the meeting"""
        try:
            # Create summary prompt
            summary_prompt = PromptTemplate(
                input_variables=["text"],
                template="""Please summarize the following meeting transcript concisely:

{text}

Provide:
1. A brief executive summary (2-3 sentences)
2. Key discussion points (5-7 bullet points)
3. Action items (list with ownership if mentioned)

Format as JSON with keys: "executive_summary", "key_points", "action_items"
"""
            )
            
            chain = LLMChain(llm=self.llm, prompt=summary_prompt)
            response = chain.run(text=transcript_text)
            
            # Parse JSON response
            try:
                result = json.loads(response)
            except:
                # Fallback if not valid JSON
                result = {
                    "executive_summary": response[:200],
                    "key_points": [response],
                    "action_items": []
                }
            
            return result
        except Exception as e:
            return {
                "executive_summary": f"Error: {str(e)}",
                "key_points": [],
                "action_items": []
            }
    
    async def generate_key_points(self, transcript_text: str) -> list:
        """Extract key points from transcript"""
        try:
            points_prompt = PromptTemplate(
                input_variables=["text"],
                template="""Extract the 5 most important points from this meeting transcript:

{text}

Return as a JSON array of strings, e.g.: ["point 1", "point 2", ...]
"""
            )
            
            chain = LLMChain(llm=self.llm, prompt=points_prompt)
            response = chain.run(text=transcript_text)
            
            try:
                return json.loads(response)
            except:
                return [response]
        except Exception as e:
            return [f"Error extracting points: {str(e)}"]
    
    async def generate_action_items(self, transcript_text: str) -> list:
        """Extract action items from transcript"""
        try:
            action_prompt = PromptTemplate(
                input_variables=["text"],
                template="""Extract all action items mentioned in this meeting transcript:

{text}

For each action item, include who is responsible if mentioned. Return as JSON array of objects:
[{{"item": "action", "owner": "person_name"}}, ...]
"""
            )
            
            chain = LLMChain(llm=self.llm, prompt=action_prompt)
            response = chain.run(text=transcript_text)
            
            try:
                return json.loads(response)
            except:
                return [{"item": response, "owner": "Unassigned"}]
        except Exception as e:
            return [{"item": f"Error: {str(e)}", "owner": "N/A"}]

# Singleton instance
summarization_service = SummarizationService()

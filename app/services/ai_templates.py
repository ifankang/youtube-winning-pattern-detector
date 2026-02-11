from typing import List
from uuid import UUID
import json
import logging
from openai import OpenAI
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.models import Video, Template, Run

logger = logging.getLogger(__name__)

client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL
)

async def generate_templates(run_id: UUID, videos: List[Video], db: Session):
    logger.info(f"Generating templates for run {run_id} with {len(videos)} videos")
    
    # Prepare prompt data
    video_summary = "\n".join([
        f"- Title: {v.title} | Views: {v.views_raw} | Channel: {v.channel_name}"
        for v in videos
    ])
    
    prompt = f"""
    Analyze these successful YouTube videos (Indonesian context):
    {video_summary}
    
    Create 10 reusable "Winning Title Templates" based on the patterns found in these successful videos.
    For each template, provide 2 example titles using the template.
    
    Return STRICT JSON format:
    [
      {{
        "template_text": "How to [Action] in [Timeframe]",
        "example_1": "How to Learn Python in 30 Days",
        "example_2": "How to Lose Weight in 2 Weeks"
      }},
      ...
    ]
    """
    
    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are a YouTube expert. Return JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Handle "templates" key if wrapped, or list directly
        templates_list = data.get("templates", data) if isinstance(data, dict) else data
        
        if not isinstance(templates_list, list):
            # Fallback if structure is unexpected
            logger.error(f"Unexpected JSON structure: {data}")
            return

        for item in templates_list:
            tmpl = Template(
                run_id=run_id,
                template_text=item.get("template_text", ""),
                example_1=item.get("example_1", ""),
                example_2=item.get("example_2", "")
            )
            db.add(tmpl)
        
        db.commit()
        logger.info("Templates generated and saved.")

    except Exception as e:
        logger.error(f"Error producing templates: {e}")
        # Non-critical failure for the run, so we just log it.
        # Ideally, update run error_message if desired, but user wants templates so maybe partial status?
        # We'll leave it as is or maybe partial if empty.

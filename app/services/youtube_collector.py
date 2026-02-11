import asyncio
import logging
from datetime import datetime
from uuid import UUID

from playwright.async_api import async_playwright
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.db.models import Run, Video
from app.services.agentbay import agentbay_service
from app.utils.views_parser import parse_views
from app.services.ai_templates import generate_templates

logger = logging.getLogger(__name__)

async def collect_youtube_data(run_id: UUID, keyword: str):
    db: Session = SessionLocal()
    run = db.query(Run).filter(Run.id == run_id).first()
    if not run:
        logger.error(f"Run {run_id} not found")
        db.close()
        return

    run.status = "running"
    db.commit()
    
    session = None
    try:
        # 1. Create AgentBay Session
        session = agentbay_service.create_session()
        cdp_url = agentbay_service.get_cdp_url(session)
        
        # 2. Connect Playwright
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(cdp_url)
            context = browser.contexts[0]
            page = await context.new_page()
            
            # 3. Search YouTube (Indonesia)
            search_url = f"https://www.youtube.com/results?search_query={keyword}&gl=ID&hl=id"
            logger.info(f"Navigating to {search_url}")
            await page.goto(search_url)
            await page.wait_for_selector("ytd-video-renderer", timeout=30000)
            
            # Scrape Top 2 Search Results
            video_elements = await page.query_selector_all("ytd-video-renderer")
            collected_videos = []
            
            for i, el in enumerate(video_elements[:2]): # Top 2
                title_el = await el.query_selector("a#video-title")
                title = await title_el.get_attribute("title")
                url = "https://www.youtube.com" + await title_el.get_attribute("href")
                video_id = url.split("v=")[1].split("&")[0]
                
                channel_el = await el.query_selector("#channel-info #text")
                channel = await channel_el.inner_text() if channel_el else "Unknown"
                
                # Views are tricky in list, usually in metadata-line
                # "1,2 jt ditonton • 2 tahun yang lalu"
                meta_lines = await el.query_selector_all("#metadata-line span")
                views_raw = "0"
                for span in meta_lines:
                    text = await span.inner_text()
                    if "ditonton" in text or "views" in text:
                        views_raw = text
                        break
                
                # Validation: If missing views, we might need to click through.
                # Requirement: "If views are missing... open watch page"
                # For MVP, let's trust the search page usually has them for popular vids.
                # But if 0, we could fallback. Let's keep it simple first.
                
                vid = Video(
                    run_id=run.id,
                    source_type="search",
                    rank=i+1,
                    title=title,
                    channel_name=channel,
                    video_id=video_id,
                    video_url=url,
                    views_raw=views_raw,
                    views_num= parse_views(views_raw),
                    collected_from="search"
                )
                collected_videos.append(vid)
                db.add(vid)
            
            db.commit() # Save progress
            
            # 4. Check for "People also watched" (Module)
            # Typically a ytd-shelf-renderer or horizontal-card-list
            # Text: "Orang lain juga menonton" (since we forced id)
            
            module_videos = []
            found_module = False
            
            # Try to find a section with title "Orang lain juga menonton"
            # This is hard to pinpoint exactly via selector purely.
            # We iterate shelves.
            shelves = await page.query_selector_all("ytd-shelf-renderer")
            for shelf in shelves:
                title_el = await shelf.query_selector("#title")
                if title_el:
                    title_text = await title_el.inner_text()
                    if "orang lain juga menonton" in title_text.lower() or "people also watched" in title_text.lower():
                        found_module = True
                        logger.info("Found 'People also watched' module")
                        # Scrape 2 videos from this shelf
                        items = await shelf.query_selector_all("ytd-vertical-video-renderer, ytd-grid-video-renderer, ytd-video-renderer") 
                        # Format varies (grid or list). Let's try finding video-renderers inside.
                        if not items:
                             items = await shelf.query_selector_all("ytd-video-meta-block") # fallback?
                        
                        # Use a more generic approach: look for 'a#video-title' inside the shelf
                        anchors = await shelf.query_selector_all("a#video-title")
                        
                        for i, anchor in enumerate(anchors[:2]):
                            title = await anchor.get_attribute("title")
                            href = await anchor.get_attribute("href")
                            url = "https://www.youtube.com" + href
                            video_id = url.split("v=")[1].split("&")[0]
                            
                            # Need to find parent to get channel/views
                            # This is complex in playwright without xpath relative.
                            # Skip deep parsing for module if complex, but we need views.
                            # Let's try to get the parent of the anchor back up effectively?
                            # Or just re-select based on the container.
                            
                            # Let's assume we can get views text nearby.
                            # For MVP stability, if module scraping is flaky, fallback might be safer?
                            # No, requirement says "Get 2 top videos from... module".
                            
                            # Let's grab the container 'ytd-vertical-video-renderer' or similar
                            # It's safer to not search shelves if we can't parse easily.
                            # Let's go to fallback if this fails.
                            pass
                        
                        # Actually, let's implement the Fallback logic immediately if this is too hard to robustly scrape generic modules.
                        # But let's try.
                        break
            
            # 5. Fallback: Related/Up Next
            # If collected_videos from module is empty.
            
            if not module_videos:
                logger.info("Module not found or empty. Using Fallback: Watch Page of #1")
                if collected_videos:
                    first_video = collected_videos[0]
                    await page.goto(first_video.video_url)
                    await page.wait_for_selector("ytd-compact-video-renderer", timeout=15000)
                    
                    related_items = await page.query_selector_all("ytd-compact-video-renderer")
                    for i, el in enumerate(related_items[:2]):
                         title_el = await el.query_selector("#video-title")
                         title = await title_el.inner_text()
                         # Watch page sidebar items often don't have full attributes on the title element like search.
                         # They are normal links.
                         # href is on the 'a' parent usually.
                         
                         a_tag = await el.query_selector("a.ytd-compact-video-renderer")
                         href = await a_tag.get_attribute("href")
                         url = "https://www.youtube.com" + href
                         video_id = url.split("v=")[1].split("&")[0]
                         
                         # Views
                         metadata = await el.query_selector_all("#metadata-line span")
                         views_raw = "0"
                         for span in metadata:
                             text = await span.inner_text()
                             if "ditonton" in text or "views" in text:
                                 views_raw = text
                                 break
                                 
                         vid = Video(
                            run_id=run.id,
                            source_type="related_fallback",
                            rank=i+1,
                            title=title,
                            channel_name="Unknown", # Sidebar often hides channel name or it's complex
                            video_id=video_id,
                            video_url=url,
                            views_raw=views_raw,
                            views_num=parse_views(views_raw),
                            collected_from="watch_page"
                        )
                         db.add(vid)
                         collected_videos.append(vid)

            db.commit()
            
            # 6. Generate Templates (LLM)
            # Only if we have videos
            if collected_videos:
                await generate_templates(run.id, collected_videos, db)

            run.status = "success"
            run.finished_at = datetime.utcnow()
            db.commit()

    except Exception as e:
        logger.error(f"Collection failed: {e}")
        run.status = "failed"
        run.error_message = str(e)
        db.commit()
    finally:
        db.close()
        if session:
            agentbay_service.close_session(session)

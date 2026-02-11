from agentbay import AgentBay
from agentbay.session_params import CreateSessionParams
from agentbay.browser.browser import BrowserOption
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class AgentBayService:
    def __init__(self):
        self.client = AgentBay(api_key=settings.AGENTBAY_API_KEY)

    def create_session(self):
        """Creates a new browser session and initializes the browser."""
        logger.info("Creating AgentBay session...")
        try:
            # Use 'browser_latest' as per docs for browser automation
            params = CreateSessionParams(image_id="browser_latest")
            result = self.client.create(params)
            
            if not result.success:
                logger.error(f"Failed to create session: {result.error_message}")
                raise Exception(f"AgentBay Session Creation Failed: {result.error_message}")
            
            session = result.session
            logger.info(f"Session created: {session.session_id}")
            
            # Initialize the browser to ensure CDP is ready
            # Using default options
            logger.info("Initializing browser...")
            init_success = session.browser.initialize(BrowserOption())
            if not init_success:
                 logger.error("Failed to initialize browser.")
                 # Try to delete session if init fails
                 self.client.delete(session)
                 raise Exception("AgentBay Browser Initialization Failed")
            
            logger.info("Browser initialized successfully.")
            return session
        except Exception as e:
            logger.error(f"Error creating agentbay session: {e}")
            raise

    def get_cdp_url(self, session) -> str:
        """Retrieves the CDP URL for the session."""
        try:
            url = session.browser.get_endpoint_url()
            if not url:
                raise Exception("CDP URL is empty or None")
            logger.info(f"Got CDP URL: {url}")
            return url
        except Exception as e:
            logger.error(f"Error getting CDP URL: {e}")
            raise

    def close_session(self, session):
        """Closes the session."""
        if not session:
            return
        logger.info(f"Closing session {session.session_id}...")
        try:
            self.client.delete(session)
        except Exception as e:
            logger.error(f"Error closing session: {e}")

agentbay_service = AgentBayService()

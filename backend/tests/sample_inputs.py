"""Sample inputs for testing the Project Roadmap Agent."""

SAMPLES = [
    {
        "title": "Sentiment Analysis API",
        "description": (
            "Build a REST API that accepts customer review text and returns "
            "sentiment scores (positive/negative/neutral) using a fine-tuned "
            "transformer model. Should handle 100 requests/second and deploy "
            "to AWS."
        ),
        "expected_type": "ml_pipeline",
        "expected_phases_min": 5,
    },
    {
        "title": "Recipe Sharing Platform",
        "description": (
            "A full-stack web app where users can create accounts, post "
            "cooking recipes with photos, search by ingredients, and bookmark "
            "favorites. Mobile-responsive, deployed to Vercel + Supabase."
        ),
        "expected_type": "web_app",
        "expected_phases_min": 5,
    },
    {
        "title": "Network Vulnerability Scanner",
        "description": (
            "A Python CLI tool that scans local network hosts for common "
            "CVEs, open ports, and misconfigurations. Generates a PDF report "
            "with severity ratings. Should work on Linux and macOS."
        ),
        "expected_type": "security_tool",
        "expected_phases_min": 4,
    },
]

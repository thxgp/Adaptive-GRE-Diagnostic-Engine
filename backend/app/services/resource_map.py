"""
Curated GRE resource map.

Maps topics to verified, stable resource links. Used to enrich
LLM-generated study plans with real URLs (no hallucinated links).
"""

GRE_RESOURCES: dict[str, list[dict]] = {
    "Algebra": [
        {
            "title": "Khan Academy - Algebra",
            "url": "https://www.khanacademy.org/math/algebra",
            "type": "Video Lessons",
            "description": "Free video lessons covering linear equations, inequalities, and quadratics.",
        },
        {
            "title": "ETS Math Review - Algebra",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/content/quantitative-reasoning.html",
            "type": "Official Guide",
            "description": "Official ETS quantitative reasoning content review and practice questions.",
        },
        {
            "title": "OpenStax - Algebra and Trigonometry",
            "url": "https://openstax.org/details/books/algebra-and-trigonometry-2e",
            "type": "Free Textbook",
            "description": "Comprehensive open-source algebra textbook with practice problems.",
        },
        {
            "title": "Paul's Online Math Notes - Algebra",
            "url": "https://tutorial.math.lamar.edu/Classes/Alg/Alg.aspx",
            "type": "Reference",
            "description": "Concise algebra review notes with worked examples.",
        },
    ],
    "Vocabulary": [
        {
            "title": "Magoosh GRE Vocabulary Flashcards",
            "url": "https://gre.magoosh.com/flashcards/vocabulary",
            "type": "Flashcards",
            "description": "1000 common GRE words organized by difficulty level.",
        },
        {
            "title": "Quizlet - GRE Vocabulary",
            "url": "https://quizlet.com/subject/gre-vocabulary/",
            "type": "Flashcards",
            "description": "Community-curated GRE word lists with spaced repetition.",
        },
        {
            "title": "Vocabulary.com - GRE Word Lists",
            "url": "https://www.vocabulary.com/lists/194479",
            "type": "Interactive Practice",
            "description": "Adaptive vocabulary practice with contextual examples.",
        },
        {
            "title": "Manhattan Prep - GRE Vocabulary",
            "url": "https://www.manhattanprep.com/gre/resources/",
            "type": "Study Guide",
            "description": "Essential GRE word lists with usage strategies.",
        },
    ],
    "Geometry": [
        {
            "title": "Khan Academy - Geometry",
            "url": "https://www.khanacademy.org/math/geometry",
            "type": "Video Lessons",
            "description": "Visual lessons on triangles, circles, coordinate geometry, and area/volume.",
        },
        {
            "title": "ETS Math Review - Geometry",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/content/quantitative-reasoning.html",
            "type": "Official Guide",
            "description": "Official GRE geometry topics and practice from ETS.",
        },
        {
            "title": "OpenStax - Geometry Supplement",
            "url": "https://openstax.org/details/books/prealgebra-2e",
            "type": "Free Textbook",
            "description": "Geometry fundamentals including area, perimeter, and Pythagorean theorem.",
        },
        {
            "title": "GeoGebra - Interactive Geometry",
            "url": "https://www.geogebra.org/geometry",
            "type": "Interactive Tool",
            "description": "Free interactive tool for visualizing geometric concepts.",
        },
    ],
    "Data Interpretation": [
        {
            "title": "Khan Academy - Statistics & Probability",
            "url": "https://www.khanacademy.org/math/statistics-probability",
            "type": "Video Lessons",
            "description": "Data analysis, graphs, charts, and statistical reasoning lessons.",
        },
        {
            "title": "ETS GRE Prep - Data Interpretation",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/content/quantitative-reasoning.html",
            "type": "Official Guide",
            "description": "Official practice for tables, graphs, and data interpretation questions.",
        },
        {
            "title": "Magoosh - GRE Quantitative Reasoning",
            "url": "https://magoosh.com/gre/gre-math/",
            "type": "Strategy Guide",
            "description": "Tips and strategies for GRE data interpretation and quantitative questions.",
        },
        {
            "title": "OpenStax - Introductory Statistics",
            "url": "https://openstax.org/details/books/introductory-statistics-2e",
            "type": "Free Textbook",
            "description": "Statistical concepts including data presentation and probability.",
        },
    ],
    "Reading Comprehension": [
        {
            "title": "ETS GRE Verbal Reasoning Practice",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/content/verbal-reasoning.html",
            "type": "Official Guide",
            "description": "Official reading comprehension passages and practice questions.",
        },
        {
            "title": "Manhattan Prep - GRE Reading Comprehension",
            "url": "https://www.manhattanprep.com/gre/resources/",
            "type": "Strategy Guide",
            "description": "Reading strategies and passage analysis techniques for GRE.",
        },
        {
            "title": "Purdue OWL - Establishing Arguments",
            "url": "https://owl.purdue.edu/owl/general_writing/academic_writing/establishing_arguments/",
            "type": "Writing Resource",
            "description": "Critical reading and argumentation skills for academic passages.",
        },
        {
            "title": "Khan Academy - Reading & Vocabulary",
            "url": "https://www.khanacademy.org/ela",
            "type": "Video Lessons",
            "description": "Reading strategies and comprehension skill building.",
        },
    ],
    "General": [
        {
            "title": "ETS Official GRE Prep",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare.html",
            "type": "Official Guide",
            "description": "Complete official GRE preparation hub with free practice materials.",
        },
        {
            "title": "ETS PowerPrep - Free Practice Tests",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/powerprep.html",
            "type": "Practice Test",
            "description": "Two free full-length GRE practice tests from ETS.",
        },
        {
            "title": "Khan Academy - GRE Prep",
            "url": "https://www.khanacademy.org/test-prep",
            "type": "Video Lessons",
            "description": "Free test prep content covering math and verbal fundamentals.",
        },
    ],
    "Test Strategy": [
        {
            "title": "ETS PowerPrep - Free Practice Tests",
            "url": "https://www.ets.org/gre/test-takers/general-test/prepare/powerprep.html",
            "type": "Practice Test",
            "description": "Two free full-length GRE practice tests simulating real test conditions.",
        },
        {
            "title": "Magoosh - GRE Study Plans",
            "url": "https://magoosh.com/gre/gre-study-plans-and-guides/",
            "type": "Study Plan",
            "description": "Structured study plans for 1-month, 3-month, and 6-month timelines.",
        },
        {
            "title": "Manhattan Prep - GRE Strategy Guides",
            "url": "https://www.manhattanprep.com/gre/resources/",
            "type": "Strategy Guide",
            "description": "Test-day strategies, time management, and section-specific tactics.",
        },
    ],
}


def get_resources_for_topic(topic: str, limit: int = 3) -> list[dict]:
    """Return curated resource links for a topic, falling back to General."""
    resources = GRE_RESOURCES.get(topic, GRE_RESOURCES["General"])
    return resources[:limit]

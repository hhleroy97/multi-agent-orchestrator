"""Task definition and source documents for the synthesis benchmark."""

TASK_PROMPT = """You are a research synthesizer. Your task is to produce a single synthesis document.

Given the following 3 source documents on the same topic, write a synthesis of 400–500 words that:
1. Captures the main agreements across the documents (where sources align).
2. Clearly identifies and explains contradictions or tensions between the sources.
3. Presents the synthesis in a coherent, balanced way without favoring any single source.
4. Uses clear, concise prose. Do not simply summarize each document in turn; integrate the ideas.

Do not add meta-commentary about the task. Output only the synthesis text."""

SOURCE_DOCS = [
    """Remote work boosts productivity, according to a 2023 Stanford study of 16,000 workers. 
    Employees working from home completed 13% more calls than office counterparts, with fewer 
    sick days and lower attrition. The study's lead author attributed gains to a quieter 
    environment and eliminated commutes. Similar findings from Owl Labs show 55% of remote 
    workers put in more hours than they did in-office. Proponents argue that flexible work 
    is the future, and that measuring "productivity" by presence was always flawed. Companies 
    like GitLab and Automattic have been fully remote for years and report strong outcomes. 
    The key is trusting employees and focusing on deliverables rather than face time.""",
    """Remote work damages productivity and culture, say executives at Goldman Sachs and 
    JPMorgan. "It doesn't work for younger people, it doesn't work for creativity, it 
    doesn't work for idea generation," argued one CEO. A 2022 Microsoft study of its own 
    workforce found that remote work reduced cross-team collaboration and made it harder 
    to onboard new hires. Another survey by the National Bureau of Economic Research 
    found that the shift to remote work lowered average productivity by 8–19%, with 
    the largest losses in collaborative and creative tasks. Critics warn that "productivity" 
    metrics like call volume miss the intangible benefits of in-person interaction—mentorship, 
    spontaneous idea-sharing, and a sense of belonging. They recommend hybrid as a 
    compromise rather than full remote.""",
    """The productivity debate is a red herring; the real issue is measurement. Most 
    studies compare incompatible metrics: some count output per hour, others self-reported 
    satisfaction, others firm-level revenue. A 2023 meta-analysis in the Journal of 
    Applied Psychology found no significant overall effect of remote work on productivity 
    when studies were standardized—effects ranged from slightly negative to slightly 
    positive depending on task type and how productivity was defined. The same analysis 
    concluded that remote work works well for focused, individual tasks but poorly for 
    brainstorming and complex coordination. The takeaway: blanket claims that remote 
    work "increases" or "decreases" productivity are misleading. The right question is 
    which tasks and which people thrive remotely, and how to structure work accordingly.""",
]

SYNTHESIS_RUBRIC = """Score the synthesis from 0 to 10 using this stricter rubric.

Use these dimensions and ranges:

1. **Accuracy (0–3.0)**  
   - 3.0: faithful to all sources, no invented claims or misattributions  
   - 1.5–2.5: mostly accurate but with minor framing errors/overstatements  
   - 0.0–1.0: substantial factual errors, conflation, or unsupported assertions

2. **Coverage of contradictions (0–3.0)**  
   - 3.0: explicitly identifies key conflicts and explains why they conflict  
   - 1.5–2.5: mentions disagreements but explanation is partial/surface-level  
   - 0.0–1.0: contradictions are mostly missed or blurred

3. **Integration & coherence (0–2.0)**  
   - 2.0: one coherent synthesis (not three mini-summaries), clear structure  
   - 1.0–1.5: generally coherent but somewhat list-like or repetitive  
   - 0.0–0.5: fragmented, hard to follow, weak integration

4. **Concision & length compliance (0–2.0)**  
   Score by word count first, then adjust for verbosity:
   - 400–500 words: 2.0
   - 350–399 or 501–550: 1.0
   - 300–349 or 551–650: 0.5
   - otherwise: 0.0
   Deduct up to 0.5 within the band for obvious repetition/filler.

Scoring rules:
- Use the full scale (avoid score clustering).
- Final score = sum of the four dimension scores (0.0–10.0), rounded to 1 decimal.
- If contradictions are weak (<=1.0), cap final score at 6.0.
- If accuracy is weak (<=1.0), cap final score at 5.0.
"""

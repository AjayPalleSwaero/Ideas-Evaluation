# Evaluating Student Innovation at Scale: Building a Multi-LLM Assessment Pipeline

*How we used human evaluation as ground truth to benchmark three AI models for assessing 30 student innovation projects, and what we learned about AI-human alignment in subjective evaluation tasks.*

---

## The Problem: Innovation Evaluation Doesn't Scale

Every year, thousands of students across India submit innovation projects to competitions like the School Innovation Marathon. Each submission needs evaluation across multiple dimensions: novelty, usefulness, feasibility, scalability, and sustainability. Traditional human evaluation is thorough but doesn't scale—imagine manually reading and scoring 100,000 submissions with consistent criteria.

This is a classic "subjective evaluation at scale" problem that many organizations face: grant reviews, essay scoring, content moderation, or any domain where human judgment is needed but human bandwidth is limited.

## Our Approach: Human Truth + Multi-Model Benchmarking  

Rather than replacing human evaluation, we decided to **calibrate** AI models against human judgment. Our hypothesis: if we can establish strong AI-human alignment on a representative sample, we can scale human-quality evaluation to larger datasets.

Here's what we built:

### The Dataset: 30 Student Projects as Ground Truth

We started with a curated sample of 30 student innovation projects, carefully selected from our historic database of over 26,700 submissions from SIM 2024-25. Our selection criteria ensured representation across:

- **Problem domains**: Technology, social issues, environmental challenges, healthcare, and education

Each project contained:
- **Problem statement**: What issue is the student trying to solve?
- **Solution description**: Their proposed approach
- **CID**: Unique identifier for tracking

These ranged from simple ideas ("solar-powered phone charger") to complex social innovations ("AI-powered crop disease detection system for small farmers").

### Human Evaluation: Establishing the Gold Standard

Before testing any AI models, we conducted thorough human evaluation using a structured rubric that we had been refining. This rubric was originally designed for human evaluators, complete with half-day training sessions to address nuances and potential misunderstandings that arise when evaluating student innovations.

**The Challenge of Adaptation**: Our original human-centered evaluation framework relied heavily on contextual understanding that came from training sessions, implicit knowledge about student capabilities across different grades, and flexible interpretation that human evaluators could apply. Converting this to work with LLMs required significant transformation.

```python
METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]

# Example evaluation criteria
{
    "novelty": {
        "1-2": "Extremely common solution, no creativity",
        "3-4": "Minor adaptations of existing solutions",
        "5-6": "Some original thinking, moderate novelty",
        "7-8": "Original approach with creative elements",
        "9-10": "Highly innovative, breakthrough thinking"
    }
    # ... similar scales for other metrics
}
```

Each project was evaluated by multiple reviewers (2-3 members), with final scores representing the human consensus. This gave us our **ground truth**: the scores and rationale that represent high-quality human judgment.

**From Human Training to LLM Prompts**: To make this framework work for LLMs, we systematically transformed our approach:

1. **Explicit Context Addition**: We embedded the contextual knowledge from our training sessions directly into system prompts
2. **Detailed Scoring Scales**: Each parameter's 1-10 scale was expanded with specific, actionable descriptions rather than general guidelines  
3. **Edge Case Documentation**: Common misunderstandings from human evaluator training were converted into explicit instructions
4. **Cultural Context Integration**: We added specific Indian educational context that human evaluators understood implicitly

The result was our comprehensive `evaluation_prompts.py` framework—maintaining the rigor of human evaluation while being executable by LLMs at scale.

### The Models: Testing Three Different Approaches

We evaluated three state-of-the-art models using identical prompts and zero-shot evaluation:

1. **GPT-4o-mini**: OpenAI's cost-optimized model
2. **GPT-5**: OpenAI's latest flagship model  
3. **Gemini 2.5 Flash**: Google's high-speed model

Each model received the same structured prompt with detailed evaluation criteria, examples of good vs. poor reasoning, and specific instructions about Indian educational context.

### The Pipeline: From Raw Ideas to Comparative Analysis

Our evaluation pipeline consists of several key components:

#### 1. Evaluation Prompt Engineering (`evaluation_prompts.py`)

We spent significant time crafting prompts that would produce consistent, well-reasoned evaluations:

```python
def build_evaluation_messages(problem: str, solution: str) -> list:
    """Build messages for LLM evaluation with structured criteria"""

    system_prompt = f"""You are a senior innovation evaluator with 15+ years
    of experience. Evaluate this student submission across 5 dimensions:

    CRITICAL INSTRUCTIONS:
    - These are school students (grades 6-12), not professional innovators
    - Consider Indian educational and resource context
    - Provide specific evidence for each score
    - Be fair but maintain rigorous standards

    Respond in JSON format with scores 1-10 and detailed reasoning.
    """

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Problem: {problem}\n\nSolution: {solution}"}
    ]
```

#### 2. Simple Evaluator (`simple_evaluator.py`)

A clean interface that abstracts the complexity of multiple LLM providers:

```python
def evaluate_innovation(cid: str, problem: str, solution: str,
                       model: str) -> dict:
    """
    Evaluate a single innovation using specified model.
    Returns structured JSON with scores and usage metrics.
    """

    messages = build_evaluation_messages(problem, solution)

    # Route to appropriate model
    if "gpt" in model:
        response, usage = _call_openai(api_key, model, messages)
    elif "gemini" in model:
        response, usage = _call_gemini(api_key, model, messages)

    return {
        "metadata": {"cid": cid, "model": model, **usage},
        "input": {"problem": problem, "solution": solution},
        "evaluation": parse_evaluation_response(response),
        "feedback": generate_student_feedback(response)
    }
```

#### 3. Batch Processing (`batch_process_sample30.py`)

For systematic evaluation across all models:

```python
def batch_process_sample30():
    """Process all 30 samples with all 3 models"""

    df = pd.read_csv("data/samples/sample30.csv")
    models = ["gpt-4o-mini", "gpt-5", "gemini-2.5-flash"]

    for idx, row in df.iterrows():
        cid = str(row['CID'])
        problem = str(row['Problem'])
        solution = str(row['Solution'])

        for model in models:
            try:
                result = evaluate_innovation(cid, problem, solution, model)
                save_result(result, output_dir)
                time.sleep(1)  # Rate limiting
            except Exception as e:
                log_error(cid, model, e)
```

This gives us 90 evaluations total (30 projects × 3 models).

#### 4. Analysis Pipeline (`process_batch_results.py`)

Converting raw JSON outputs into a structured comparison format:

```python
def process_batch_results(input_dir: Path, output_path: Path,
                         human_csv_path: Path):
    """
    Process all JSON files and create Excel with AI vs Human comparison.
    Includes visual color coding for alignment analysis.
    """

    # Extract all AI evaluations
    results_by_cid = {}
    for json_file in input_dir.glob("*.json"):
        data = json.load(open(json_file))
        cid = data['metadata']['cid']
        model = data['metadata']['llm_model']

        results_by_cid[cid][model] = {
            'evaluation': data['evaluation']['scores'],
            'feedback': data['feedback']['student_feedback']
        }

    # Merge with human evaluations
    human_scores = load_human_scores(human_csv_path)

    # Create Excel with visual comparison
    create_comparison_excel(results_by_cid, human_scores, output_path)
```

## Key Implementation Details

### Prompt Engineering for Consistency

Getting consistent evaluations required careful prompt design. Key elements that improved performance:

1. **Clear role definition**: "Senior innovation evaluator with 15+ years experience"
2. **Context awareness**: Explicit mention of Indian student context and grade levels
3. **Structured output**: JSON format with required fields
4. **Specific examples**: "Score 7-8 means original approach with creative elements"
5. **Evidence requirement**: "Provide specific evidence for each score"

### Handling API Rate Limits and Costs

With 90 API calls across different providers, we implemented:

```python
# Rate limiting
time.sleep(1)  # Between calls

# Error handling with retries
def call_with_retry(api_call, max_retries=3):
    for attempt in range(max_retries):
        try:
            return api_call()
        except RateLimitError:
            wait_time = 2 ** attempt
            time.sleep(wait_time)
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
```

### Visual Analysis System

Rather than just generating numbers, we created a visual analysis system that makes patterns immediately obvious:

```python
# Color coding based on AI-human alignment
if ai_range == human_range and ai_group == human_group:
    cell.fill = PatternFill("solid", fgColor="00C851")  # Bright green
elif ai_range == human_range or ai_group == human_group:
    cell.fill = PatternFill("solid", fgColor="FFD700")  # Bright gold
else:
    cell.fill = PatternFill("solid", fgColor="FF4444")  # Bright red
```

This creates an Excel sheet where alignment patterns jump out visually—green for perfect matches, yellow for partial alignment, red for disagreement.

## Results: What We Learned About AI-Human Alignment

### Overall Performance Metrics

After processing all 90 evaluations, here's what we found:

| Model | Perfect Match | Partial Match | No Match | Total Cases |
|-------|---------------|---------------|----------|-------------|
| **GPT-5** | 67 (44.7%) | 25 (16.7%) | 58 (38.7%) | 150 |
| **GPT-4o-mini** | 68 (45.3%) | 23 (15.3%) | 59 (39.3%) | 150 |
| **Gemini** | 53 (35.3%) | 19 (12.7%) | 78 (52.0%) | 150 |

*Note: Total cases = 30 projects × 5 metrics = 150 evaluation points per model*

### Surprising Finding: GPT-4o-mini Matches GPT-5

Our analysis revealed that GPT-4o-mini performed essentially identically to GPT-5 in human alignment, with both models achieving the same overall score. However, this surface-level equivalence masks important nuances:

**Performance Breakdown**:
- **Perfect Match**: GPT-5 (44.7%) vs GPT-4o-mini (45.3%)
- **Partial Match**: GPT-5 (16.7%) vs GPT-4o-mini (15.3%)  
- **No Match**: GPT-5 (38.7%) vs GPT-4o-mini (39.3%)

**Key Insights**:
1. **Structured Evaluation Advantage**: For our highly structured, rubric-based evaluation task, model size showed diminishing returns
2. **Cost-Effectiveness**: GPT-4o-mini offers significant cost savings (~10x cheaper) with virtually identical performance
3. **Task-Specific Performance**: This equivalence may not generalize to other evaluation domains requiring more complex reasoning

**Important Caveats**: This finding is specific to structured educational innovation evaluation. Both models struggled with similar edge cases (39% no-match rate), and for unstructured or complex reasoning tasks, GPT-5's advantages may be more pronounced.

### Metric-Specific Performance

Some metrics proved easier for AI models to evaluate than others:

| Metric | Perfect Match Rate |
|--------|-------------------|
| **Sustainability** | 61.1% |
| **Novelty** | 46.7% |
| **Usefulness** | 38.9% |
| **Feasibility** | 31.1% |
| **Scalability** | 31.1% |

**Sustainability** evaluations showed the highest AI-human alignment, possibly because they involve more objective criteria (environmental impact, resource requirements). **Scalability** and **Feasibility** showed the lowest alignment, suggesting these require more subjective judgment that's harder for models to replicate.

### Where Models Disagree with Humans: Pattern Analysis Through Systematic Review

Looking at the "No Match" cases (39% of evaluations) revealed critical patterns. Rather than analyzing these ad-hoc, we followed a systematic approach inspired by evaluation methodology best practices, with our Inquilab core program team acting as domain experts for each category.

**Common Disagreement Patterns**:

1. **Innovation Overestimation in Known Domains**:
   - *Example*: Student proposed biomimicry-based protective masks using shark scale properties
   - Human evaluation: Novelty 5-6 (good application but biomimicry itself is established)
   - LLM evaluation: Novelty 9 (highly original approach)
   - Issue: LLM overvalued the application of existing biomimicry principles, missing that such nature-inspired solutions are increasingly common in student projects

2. **Implementation Complexity Underestimation**:
   - *Example*: "Automated gardening system with continuous monitoring of soil moisture, temperature, and humidity"
   - Human evaluation: Feasibility 3-4 (challenging integration for student implementation)
   - LLM evaluation: Feasibility 7 (realistic using existing technology)
   - Issue: LLM failed to account for the practical challenges students face in integrating multiple sensors and automation systems

**Our Systematic Review Process**: Instead of committee-based analysis, we assigned domain expertise roles—technical feasibility to our senior engineering mentor, educational appropriateness to our curriculum expert, and social impact assessment to our program manager with field experience. This "benevolent dictator" approach allowed rapid iteration while maintaining evaluation quality.

### The Development Process: Learning Through Product Team Collaboration

Our approach evolved significantly once we involved the Inquilab core product team in the evaluation process. Rather than trying to perfect the prompts in isolation, we started systematically incorporating feedback from domain experts who understood both the student context and evaluation nuances.

The product team's involvement was crucial—they could immediately spot when LLM evaluations missed cultural context or overestimated student capabilities. This led to multiple rounds of prompt refinement, with each iteration better capturing the implicit knowledge that experienced human evaluators bring to the process.

**Key insight**: Domain expertise proved non-negotiable. Technical prompt engineering skills alone weren't sufficient—we needed evaluators who understood the Indian educational context, student capability ranges, and the practical constraints of implementation.

### The Long Tail Problem

Perfect alignment occurred in ~45% of cases, but that means 55% of evaluations had some degree of disagreement. For high-stakes evaluation, this suggests a hybrid approach: AI for initial screening, human review for borderline cases.

## Practical Applications and Lessons Learned

### When This Approach Works Well

Our pipeline works best for:
- **Structured evaluation criteria** with clear rubrics
- **Large-scale screening** where perfect accuracy isn't required
- **Consistent baseline evaluation** before human review
- **Training new human evaluators** by showing AI reasoning

### When to Be Cautious

We found limitations in:
- **High-stakes decisions** where errors have serious consequences  
- **Cultural nuance** that requires deep contextual understanding
- **Edge cases** that fall outside training distribution
- **Novel domains** where evaluation criteria are still evolving

### Cost-Benefit Analysis

Running 90 evaluations cost approximately:
- **GPT-4o-mini**: ~$2.50
- **GPT-5**: ~$8.00  
- **Gemini 2.5 Flash**: ~$1.20

Human evaluation of 30 projects took approximately 15 hours of expert time. Even accounting for the 55% cases requiring human review, the hybrid approach represents significant time and cost savings.

## Building Your Own Evaluation Pipeline

If you're facing a similar subjective evaluation challenge, here's a framework you can adapt:

### 1. Start with Human Ground Truth
```python
# Create a representative sample (20-50 items)
# Get high-quality human evaluation
# Document your rubric clearly
# Measure inter-rater reliability
```

### 2. Engineer Your Prompts Systematically
```python
# Define clear roles and context
# Provide specific examples
# Require structured output (JSON)
# Include reasoning requirements
# Test prompt variations on your sample
```

### 3. Benchmark Multiple Models
```python
# Test 2-3 different models
# Use identical prompts across models
# Measure alignment with human truth
# Consider cost vs. performance tradeoffs
```

### 4. Build Analysis Tools
```python
# Create visual comparison systems
# Generate summary statistics
# Identify patterns in disagreement
# Build feedback loops for improvement
```

### 5. Design Your Hybrid System
```python
# Use AI for initial screening
# Flag borderline cases for human review
# Maintain human oversight for final decisions
# Continuously measure and improve alignment
```

## The Broader Implications

This work sits at the intersection of several important trends:

**AI Evaluation**: As models become more capable, understanding where they align with human judgment becomes crucial for deployment decisions.

**Human-AI Collaboration**: Rather than replacement, the most effective approach often involves thoughtful division of labor between humans and AI.

**Scale vs. Quality**: Perfect evaluation quality may not be necessary for all use cases—understanding the "good enough" threshold enables practical applications.

**Evaluation Methodology**: Systematic benchmarking against human experts provides a principled way to validate AI performance in subjective domains.

## Future Directions

Several extensions could improve this approach:

1. **Production Monitoring**: Moving from batch evaluation to continuous assessment of new submissions
2. **Failure Mode Classification**: More systematic categorization of misalignment types based on evaluation methodology best practices
3. **Cost Optimization**: Exploring smaller models for specific evaluation subtasks where perfect accuracy isn't required
4. **Confidence Scoring**: Models that can indicate uncertainty for human handoff
5. **Multi-Modal Evaluation**: Incorporating diagrams, prototypes, or video demonstrations
6. **Multi-Cultural Adaptation**: Extending our framework to other educational contexts beyond India

**Learning from Evaluation Research**: Our approach aligns with systematic LLM evaluation methodology principles—starting with error analysis rather than jumping to automated evaluation, focusing on binary decisions over numerical scales, and involving domain experts throughout the process. As evaluation methodology continues to evolve, we plan to incorporate new best practices for production monitoring and cost optimization while maintaining our focus on actionable improvement rather than perfect evaluation.

## Code and Data Availability

The complete pipeline is available for adaptation to your own evaluation challenges. Key components:

- **Evaluation prompts** (`evaluation_prompts.py`): Structured prompt templates
- **Multi-model evaluator** (`simple_evaluator.py`): API abstraction layer
- **Batch processing** (`batch_process_sample30.py`): Systematic evaluation workflow
- **Analysis pipeline** (`process_batch_results.py`): Visual comparison generation
- **Statistical summary** (`compute_alignment_summary.py`): Quantitative analysis

The modular design makes it straightforward to adapt for different domains, models, or evaluation criteria.

---

Building effective AI evaluation systems requires careful attention to prompt engineering, systematic benchmarking against human judgment, and honest assessment of limitations. While perfect AI-human alignment remains elusive, understanding where models agree and disagree with human evaluators enables practical hybrid systems that scale human judgment effectively.

The key insight: instead of asking "can AI replace human evaluation?", ask "where can AI effectively augment human evaluation?" The answer, as we've shown, depends on careful measurement and thoughtful system design.

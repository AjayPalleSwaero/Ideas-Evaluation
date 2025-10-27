# SIM-AI: Multi-LLM Student Innovation Evaluation Pipeline

A comprehensive pipeline for evaluating student innovation projects using multiple Large Language Models (LLMs) and comparing their performance against human expert evaluation.

## 🎯 Project Overview

This project tackles the challenge of **subjective evaluation at scale** by building a systematic pipeline to:
- Evaluate student innovation projects across multiple dimensions
- Compare AI model performance against human expert judgment  
- Provide actionable feedback to students
- Scale high-quality evaluation to large datasets

Read our detailed analysis in [technical_blog_post.md](technical_blog_post.md).

## 📊 Key Results

We tested 3 state-of-the-art models on 30 student projects:

| Model | Perfect Match | Partial Match | No Match |
|-------|---------------|---------------|----------|
| **GPT-5** | 44.7% | 16.7% | 38.7% |
| **GPT-4o-mini** | 45.3% | 15.3% | 39.3% |
| **Gemini 2.5 Flash** | 35.3% | 12.7% | 52.0% |

**Key Finding**: GPT-4o-mini matched GPT-5's performance at ~10x lower cost for structured educational evaluation tasks.

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  Student        │    │  Multi-LLM       │    │  Analysis &     │
│  Projects       │───▶│  Evaluation      │───▶│  Comparison     │
│  (Problem +     │    │  Pipeline        │    │  with Human     │
│  Solution)      │    │                  │    │  Ground Truth   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │  Structured      │
                       │  Feedback        │
                       │  Generation      │
                       └──────────────────┘
```

## 🔧 Components

### Core Evaluation Pipeline
- **`simple_evaluator.py`**: Clean API abstraction for multiple LLM providers
- **`evaluation_prompts.py`**: Structured prompt templates (example/sanitized version)
- **`feedback_prompts.py`**: Student feedback generation prompts (example/sanitized version)
- **`batch_process_sample30.py`**: Systematic batch evaluation workflow

### Analysis Tools
- **`process_batch_results.py`**: Convert JSON outputs to Excel with visual comparison
- **`compute_alignment_summary.py`**: Statistical analysis of AI-human alignment
- **`analyze_human_ai_alignment_with_excel_output.py`**: Comprehensive alignment analysis

### Data Structure
```
data/
├── samples/           # Student project samples
├── processed/         # Human evaluation scores
└── analysis/          # Batch results and summaries
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up API Keys
```bash
export OPENAI_API_KEY="your_openai_key"
export GEMINI_API_KEY="your_gemini_key"
```

### 3. Prepare Your Data
Format your student projects as CSV with columns:
- `CID`: Unique identifier
- `Problem`: Problem statement
- `Solution`: Proposed solution

### 4. Customize Evaluation Prompts
Edit `evaluation_prompts.py` to match your evaluation criteria. The current version contains example prompts - replace with your domain-specific prompts.

### 5. Run Evaluation
```bash
# Single evaluation
python simple_evaluator.py

# Batch processing
python batch_process_sample30.py

# Analysis
python process_batch_results.py
```

## 📋 Evaluation Metrics

Our framework evaluates submissions across 5 dimensions:

1. **Novelty (1-10)**: How original and creative is the approach?
2. **Usefulness (1-10)**: How valuable would this solution be?
3. **Feasibility (1-10)**: How realistic is implementation?
4. **Scalability (1-10)**: Can this solution scale up?
5. **Sustainability (1-10)**: Is this environmentally sustainable?

## 🔄 Workflow

1. **Ground Truth Establishment**: Human experts evaluate a representative sample
2. **Prompt Engineering**: Craft structured prompts with clear criteria
3. **Multi-Model Evaluation**: Test multiple LLMs with identical prompts
4. **Comparative Analysis**: Measure alignment with human judgment
5. **Hybrid System Design**: Use AI for screening, humans for edge cases

## 📈 Analysis Features

### Visual Comparison System
- Color-coded Excel output showing AI vs human alignment
- Green: Perfect match, Yellow: Partial match, Red: Disagreement
- Statistical summaries and trend analysis

### Performance Metrics
- Perfect match rates by model and metric
- Cost-benefit analysis across different LLMs
- Disagreement pattern identification

## ⚠️ Important Notes

### Prompt Security
This public repository contains **example/sanitized prompts only**. The actual prompts used in our study are not included for IP protection. To use this pipeline:

1. Replace example prompts in `evaluation_prompts.py` with your domain-specific criteria
2. Customize `feedback_prompts.py` for your feedback style
3. Adjust evaluation metrics to match your assessment needs

### Model Performance Context
- Results are specific to structured educational innovation evaluation
- Performance may vary significantly for other domains
- Cost-effectiveness findings may not generalize to complex reasoning tasks

## 🤝 Contributing

We welcome contributions to improve the evaluation pipeline:

1. Fork the repository
2. Create a feature branch
3. Add your improvements
4. Submit a pull request

Areas for contribution:
- Support for additional LLM providers
- Enhanced analysis visualizations
- Multi-language evaluation support
- Performance optimization

## 📄 License

[Specify your license here]

## 📞 Contact

For questions about the methodology or implementation:
- Technical details: See [technical_blog_post.md](technical_blog_post.md)
- Issues: Open a GitHub issue
- Research collaboration: [Contact information]

## 🙏 Acknowledgments

This work was conducted as part of the School Innovation Marathon (SIM) program. Special thanks to the human evaluators who provided the ground truth data that made this analysis possible.

---

**Note**: This repository provides the technical framework for multi-LLM evaluation pipelines. Adapt the prompts and criteria to your specific evaluation domain for best results.
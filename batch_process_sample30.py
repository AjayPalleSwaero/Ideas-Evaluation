"""
Process all 30 samples from sample30.csv with all 3 models
Save outputs in same format as raw_data_complete/json
"""

import json
import pandas as pd
import time
from datetime import datetime
from pathlib import Path
from simple_evaluator import evaluate_innovation

def batch_process_sample30():
    """Process all 30 samples with all 3 models"""
    
    # Load sample30.csv
    df = pd.read_csv("data/samples/sample30.csv")
    
    print("🚀 BATCH PROCESSING SAMPLE30.CSV")
    print("=" * 60)
    print(f"Total samples: {len(df)}")
    print(f"Models: gpt-4o-mini, gpt-5, gemini-2.5-flash")
    print("=" * 60)
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"batch_results_{timestamp}")
    output_dir.mkdir(exist_ok=True)
    
    # Models to test
    models = ["gpt-4o-mini", "gpt-5", "gemini-2.5-flash"]
    
    # Statistics tracking
    stats = {
        "total_samples": len(df),
        "total_models": len(models),
        "success_count": 0,
        "error_count": 0,
        "start_time": datetime.now().isoformat(),
        "results": []
    }
    
    # Process each sample
    for idx, row in df.iterrows():
        cid = str(int(row['CID']))
        problem = str(row['Problem'])
        solution = str(row['Solution'])
        
        print(f"\n📊 Processing Sample {idx+1}/{len(df)} - CID: {cid}")
        print(f"Problem: {problem[:80]}...")
        print("-" * 50)
        
        sample_results = {
            "cid": cid,
            "sample_index": idx + 1,
            "problem": problem,
            "solution": solution,
            "models": {}
        }
        
        # Test each model for this sample
        for model in models:
            model_start = time.time()
            print(f"  🤖 {model}... ", end="", flush=True)
            
            try:
                # Run evaluation and feedback
                result = evaluate_innovation(
                    cid=cid,
                    problem=problem,
                    solution=solution,
                    llm_model=model,
                    mode="all"
                )
                
                # Check for errors
                eval_error = result["errors"]["evaluation_error"]
                feedback_error = result["errors"]["feedback_error"]
                
                if eval_error or feedback_error:
                    print(f"❌ Error")
                    sample_results["models"][model] = {
                        "status": "error",
                        "evaluation_error": eval_error,
                        "feedback_error": feedback_error,
                        "processing_time": time.time() - model_start
                    }
                    stats["error_count"] += 1
                else:
                    # Save individual JSON file (same format as raw_data_complete/json)
                    filename = f"{cid}_{result['metadata']['timestamp'].replace(':', '-').replace('.', '_')}_{model}.json"
                    json_path = output_dir / filename
                    
                    with open(json_path, 'w', encoding='utf-8') as f:
                        json.dump(result, f, indent=2, ensure_ascii=False)
                    
                    # Extract key metrics
                    scores = result["evaluation"]["scores"]
                    metadata = result["metadata"]
                    
                    sample_results["models"][model] = {
                        "status": "success",
                        "file_saved": str(json_path),
                        "novelty": scores['novelty']['score'],
                        "usefulness": scores['usefulness']['score'],
                        "feasibility": scores['feasibility']['score'],
                        "scalability": scores['scalability']['score'],
                        "sustainability": scores['sustainability']['score'],
                        "total_tokens": metadata['total_tokens'],
                        "total_cost": metadata['total_cost_usd'],
                        "response_time": metadata['total_time_seconds'],
                        "processing_time": time.time() - model_start,
                        "student_feedback_chars": len(result["feedback"]["student_feedback"]),
                        "idea_feedback_chars": len(result["feedback"]["idea_feedback"])
                    }
                    
                    print(f"✅ ({metadata['total_tokens']:,} tokens, {metadata['total_time_seconds']:.1f}s)")
                    stats["success_count"] += 1
                
            except Exception as e:
                print(f"❌ Exception: {str(e)[:50]}...")
                sample_results["models"][model] = {
                    "status": "exception",
                    "error": str(e),
                    "processing_time": time.time() - model_start
                }
                stats["error_count"] += 1
            
            # Rate limiting courtesy
            time.sleep(0.5)
        
        stats["results"].append(sample_results)
        
        # Progress update every 5 samples
        if (idx + 1) % 5 == 0:
            success_rate = (stats["success_count"] / ((idx + 1) * len(models))) * 100
            print(f"\n📈 Progress: {idx+1}/{len(df)} samples | Success rate: {success_rate:.1f}%")
    
    # Final statistics
    stats["end_time"] = datetime.now().isoformat()
    stats["total_processing_time"] = (datetime.fromisoformat(stats["end_time"]) - datetime.fromisoformat(stats["start_time"])).total_seconds()
    stats["success_rate"] = (stats["success_count"] / (len(df) * len(models))) * 100
    
    # Save summary statistics
    summary_file = output_dir / "batch_summary.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    
    # Create CSV summary for easy analysis
    csv_data = []
    for sample in stats["results"]:
        for model, result in sample["models"].items():
            if result["status"] == "success":
                csv_data.append({
                    "CID": sample["cid"],
                    "Sample_Index": sample["sample_index"],
                    "Model": model,
                    "Novelty": result["novelty"],
                    "Usefulness": result["usefulness"],
                    "Feasibility": result["feasibility"],
                    "Scalability": result["scalability"],
                    "Sustainability": result["sustainability"],
                    "Total_Tokens": result["total_tokens"],
                    "Response_Time": result["response_time"],
                    "Student_Feedback_Chars": result["student_feedback_chars"],
                    "Idea_Feedback_Chars": result["idea_feedback_chars"]
                })
    
    if csv_data:
        csv_df = pd.DataFrame(csv_data)
        csv_file = output_dir / "batch_results.csv"
        csv_df.to_csv(csv_file, index=False)
        print(f"\n📊 CSV summary saved: {csv_file}")
    
    print(f"\n🎯 BATCH PROCESSING COMPLETE")
    print("=" * 40)
    print(f"✅ Successful evaluations: {stats['success_count']}")
    print(f"❌ Failed evaluations: {stats['error_count']}")
    print(f"📈 Success rate: {stats['success_rate']:.1f}%")
    print(f"⏱️  Total time: {stats['total_processing_time']:.1f} seconds")
    print(f"📁 Results saved in: {output_dir}")
    print(f"📄 Summary file: {summary_file}")
    
    # Model performance summary
    model_stats = {}
    for sample in stats["results"]:
        for model, result in sample["models"].items():
            if model not in model_stats:
                model_stats[model] = {"success": 0, "total": 0, "avg_tokens": 0, "avg_time": 0}
            
            model_stats[model]["total"] += 1
            if result["status"] == "success":
                model_stats[model]["success"] += 1
                model_stats[model]["avg_tokens"] += result["total_tokens"]
                model_stats[model]["avg_time"] += result["response_time"]
    
    print(f"\n📊 MODEL PERFORMANCE:")
    for model, stats_data in model_stats.items():
        success_rate = (stats_data["success"] / stats_data["total"]) * 100
        if stats_data["success"] > 0:
            avg_tokens = stats_data["avg_tokens"] / stats_data["success"]
            avg_time = stats_data["avg_time"] / stats_data["success"]
            print(f"   {model}: {success_rate:.1f}% success ({stats_data['success']}/{stats_data['total']}) | Avg: {avg_tokens:,.0f} tokens, {avg_time:.1f}s")
        else:
            print(f"   {model}: {success_rate:.1f}% success ({stats_data['success']}/{stats_data['total']})")

if __name__ == "__main__":
    batch_process_sample30()
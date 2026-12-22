import json
from pathlib import Path

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required


controlled_api = Blueprint(
    "controlled_research",
    __name__
)


RESULTS_DIRECTORY = (

    Path(__file__).resolve().parent

    / "controlled_results"

)


@controlled_api.get("/api/research/controlled")
@jwt_required()
def get_controlled_research():

    if not RESULTS_DIRECTORY.exists():

        return jsonify({

            "status": "not_available",

            "message": "No controlled evaluation has been executed."

        })


    result_files = sorted(

        RESULTS_DIRECTORY.glob("*/controlled_results.json"),

        reverse=True

    )


    for result_file in result_files:

        try:

            data = json.loads(

                result_file.read_text(encoding="utf-8")

            )

        except (OSError, json.JSONDecodeError):

            continue


        records = data.get("records", [])

        summary = data.get("summary", [])


        if not records or not summary:

            continue


        benchmark = [

            row for row in summary

            if row.get("experiment") == "benchmark"

        ]


        ablation = [

            row for row in summary

            if row.get("experiment") == "ablation"

        ]


        cases = {}

        heir_rankings = {}

        full_heir_rankings = {}


        for record in records:

            case_id = record.get("case_id")

            if not case_id:

                continue


            method = record.get("method")

            experiment = record.get("experiment")


            if experiment == "benchmark":

                case = cases.setdefault(case_id, {

                    "case_id": case_id,

                    "repository": record.get("repository"),

                    "decision": record.get("decision"),

                    "commit_sha": record.get("commit_sha"),

                    "metrics": {}

                })


                case["metrics"][method] = {

                    "precision": record.get("precision_at_k"),

                    "recall": record.get("recall_at_k"),

                    "f1": record.get("f1_at_k"),

                    "ndcg": record.get("ndcg_at_k")

                }


            if experiment == "benchmark" and method == "HEIR":

                heir_rankings[case_id] = record.get(

                    "predicted_files", []

                )


            if experiment == "ablation" and method == "Full_HEIR":

                full_heir_rankings[case_id] = record.get(

                    "predicted_files", []

                )


        shared_cases = (

            set(heir_rankings)

            & set(full_heir_rankings)

        )


        consistent = (

            bool(shared_cases)

            and set(heir_rankings) == set(full_heir_rankings)

            and all(

                heir_rankings[case_id]

                == full_heir_rankings[case_id]

                for case_id in shared_cases

            )

        )


        repositories = {

            case["repository"]

            for case in cases.values()

            if case.get("repository")

        }


        return jsonify({

            "status": "available",

            "run_id": result_file.parent.name,

            "evaluation_type": data.get("evaluation_type"),

            "k": data.get("k"),

            "evaluated_cases": len(cases),

            "repository_count": len(repositories),

            "failed_cases": len(data.get("failures", [])),

            "heir_consistent": consistent,

            "consistency_cases": len(shared_cases),

            "benchmark": benchmark,

            "ablation": ablation,

            "cases": list(cases.values()),

            "limitations": data.get("limitations", [])

        })


    return jsonify({

        "status": "not_available",

        "message": "No completed controlled evaluation results found."

    })

import json

from pipeline import DecimethPipeline


repo_url = input(
    "Enter GitHub repository URL: "
)

decision = input(
    "Enter engineering decision: "
)

pipeline = DecimethPipeline()

result = pipeline.run(
    repo_url,
    decision
)

print("\n" + "=" * 60)

print("DECIMETH ENGINEERING DECISION REPORT")

print("=" * 60)

print(
    json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    )
)

with open(
    "engineering_report.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        result,
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nReport saved to engineering_report.json")

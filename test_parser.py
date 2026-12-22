from core.decision_parser import DecisionParser

parser = DecisionParser()

decision = input("Enter engineering decision: ")

result = parser.parse(decision)

print("\nDECISION PARSER OUTPUT\n")
print(result.model_dump_json(indent=4))
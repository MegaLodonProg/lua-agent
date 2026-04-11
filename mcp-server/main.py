from agents.planner import plan
from agents.coder import generate_code
from agents.reviewer import review
from agents.fixer import fix


def run_planner(task):
    context = ""
    max_rounds = 2

    for i in range(max_rounds):
        result = plan(task, context)

        if result.get("status") == "ok":
            return result["plan"]

        elif result.get("status") == "need_info":
            questions = result.get("questions", [])[:3]

            print("\n Уточняющие вопросы:")
            answers = []

            for q in questions:
                ans = input(q + "\n> ")
                answers.append(f"{q} -> {ans}")

            context += "\n" + "\n".join(answers)

    print("\nНедостаточно данных, генерируем по предположениям...")
    return "Использовать стандартные предположения о входных данных"


def run(task: str):
    flag = 0
    for i in range(3):
        print("Planner:\n")
        p = plan(task)
        print(p)

    print("\nCoder:\n")
    code = generate_code(task, p)
    print(code)

    print("\nReviewer:\n")
    r = review(code)
    print(r)

    if "OK" not in r:
        for i in range(20):
            r = review(code)
            if "OK" in r:
                flag = 1
                break
            code = fix(code, r)
    if flag:
        print("Код рабочий")
    else:
        print(f"Есть ошибки:\n{r}")

    print("\nФинальный код:\n", code)


if __name__ == "__main__":
    query = input("Введите задачу: ")
    run(query)

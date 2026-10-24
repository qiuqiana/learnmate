from pydantic import BaseModel,ConfigDict,Field,ValidationError

#表示定义一个名为 StudyStep 的数据模型，使用 Pydantic 提供的校验能力
class StudyStep(BaseModel):
    model_config = ConfigDict(
        extra="forbid", #拒绝未定义的额外字段
        strict=True,  #严格检查类型，例如不把 "30" 自动转成整数
        str_strip_whitespace=True  #去掉字符串两端空白，再进行长度等检查
    )

    title:str = Field(min_length=1,max_length=60)
    minutes:int = Field(gt=0,le=180) #规定：类型必须是整数;gt=0：大于零;le=180：小于或等于180。

class StudyPlan(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )
    topic: str = Field(min_length=1, max_length=60)
    steps:list[StudyStep] = Field(min_length=1,max_length=5)  #表示 steps 是一个列表，其中每项都必须符合 StudyStep 的规则，并且有1—5项

def main():
    raw_text = """
        {
          "topic": "Python函数",
          "steps": [
            {
              "title": "理解参数与返回值",
              "minutes": 30
            },
            {
              "title": "编写一个分钟转小时的函数",
              "minutes": 20
            }
          ]
        }
        """

    try:
        plan = StudyPlan.model_validate_json(raw_text)  #会尝试解析 JSON 文本，并按照模型验证数据。不符合要求时，抛出 ValidationError
        #成功得到的 plan 是数据模型对象，可以通过属性访问plan.topic
    except ValidationError as error:
        print("学习计划校验失败：")
        print(error)
        return

    print("学习计划校验通过。")
    print("学习主题：", plan.topic)

    total_minutes = 0

    for step in plan.steps:
        print(f"-{step.title}:{step.minutes} 分钟")
        total_minutes += step.minutes

    print(f"总时长：{total_minutes} 分钟")
    print("转换为字典：", plan.model_dump())  #转换为普通 Python 字典

if __name__ == "__main__":
    main()
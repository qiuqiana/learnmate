import asyncio
from time import perf_counter

async def simulate_request(name,delay):  #定义协程函数
    print(f"{name}：开始")

    await asyncio.sleep(delay)   #异步等待指定秒数

    print(f"{name}：完成")
    return f"{name}的结果"

async def run_sequential():
    print("\n===== 顺序执行 =====")
    start = perf_counter()   #开始时间

    result_a = await simulate_request("任务 A",1)
    result_b = await simulate_request("任务 B",1)
    result_c = await simulate_request("任务 C", 1)

    elapsed = perf_counter() - start

    print("返回结果：",[result_a,result_b,result_c])
    print(f"顺序执行耗时：{elapsed:.2f} 秒。")

async def run_concurrent():
    print("\n===== 并发执行 =====")
    start = perf_counter()

    results = await asyncio.gather(  #asyncio.gather()	安排多个协程并发执行，并收集结果
        simulate_request("任务 A", 1),
        simulate_request("任务 B", 1),
        simulate_request("任务 C", 1)
    )

    elapsed = perf_counter() - start

    print("返回结果：",results)
    print(f"并发执行耗时：{elapsed:.2f} 秒。")

async def main():
    await run_sequential()
    await run_concurrent()

if __name__ == "__main__":
    asyncio.run(main())  #启动事件循环，运行主协程

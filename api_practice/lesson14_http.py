import httpx

URL = "http://127.0.0.1:8765/health.json" #成功请求
#URL = "http://127.0.0.1:8765/missing.json" #资源不存在

def main():
    try:
        #httpx.get()	发送 GET 请求
        responses = httpx.get(
            URL,timeout=5.0, #设置网络操作的超时时间
            trust_env=False  #本地练习不使用环境变量中的代理配置
        )

        print("状态码：",responses.status_code) #获取状态码
        print("响应类型：",responses.headers.get("content-type")) #获取响应头，其中包含内容类型等信息

        # 获得响应后，先检查状态，再解析数据。
        responses.raise_for_status() #对非成功状态抛出 HTTPStatusError

        data = responses.json() #将响应中的 JSON 解析为 Python 数据

        print("响应数据：",data)
        print("服务名称：",data["service"])
        print("服务状态：",data["status"])
        print("服务版本：",data["version"])

    except httpx.HTTPStatusError as error:
        print(f"服务返回错误状态码：{error.response.status_code}")

    except httpx.RequestError as error:
        print(f"请求未能正常完成:{error}")


if __name__ =="__main__":
    main()
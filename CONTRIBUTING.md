# Contributing

感谢愿意一起改。这个项目优先保证“可复现、可核对、可解释”，不追求模型花活。

## 开发

```bash
python -m venv .venv
.venv/bin/pip install -e ".[web,docs,rag]"
.venv/bin/python -m unittest discover -s tests -v
```

前端：

```bash
cd web
npm install
npm run dev
```

## 提交前

- 新增规则/提示词，必须配一个测试；
- 不要提交真实合同、姓名、电话、身份证、`.env`；
- 改了法条/案例，更新 `data/laws/sources.json`；
- 改了评测口径，更新 `docs/eval-protocol.md` 和 `data/eval/`。

## 代码风格

- Python：`ruff`，行宽 100；
- 前端：保持现有 React 函数组件风格；
- 中文注释优先，变量名英文。

## Pull Request

1. 说明改了什么、为什么；
2. 附测试结果；
3. 涉及风险判断的改动，附 1–2 个例子；
4. 不把“模型感觉”当证据，尽量给可核对输出。

## 联系

- 邮箱：**3201344892@qq.com**
- 欢迎一起维护：合同样本、法规/案例、评测、前端、部署、文档。
- 详见 [MAINTAINERS.md](MAINTAINERS.md)。

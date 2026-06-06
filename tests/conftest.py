import sys
import pytest
from unittest.mock import MagicMock

# ── 预置 mock 模块 ──
# PR1+2+3 的 batch_builder / batch_context 模块尚未合并到 master，
# 注入 mock 防止导入 screenplay_generator 等 Agent 时 ModuleNotFoundError。
if "backend.utils.batch_context" not in sys.modules:
    _mock_bc = MagicMock()
    _mock_bc.build_batch_context = MagicMock(return_value={})
    sys.modules["backend.utils.batch_context"] = _mock_bc
if "backend.utils.batch_builder" not in sys.modules:
    sys.modules["backend.utils.batch_builder"] = MagicMock()


@pytest.fixture
def sample_novel_3ch():
    """3 章节样本小说 — 供所有 Agent 测试使用"""
    return """第一章 祠堂对峙

张三站在祠堂中央，面对着祖先的牌位。他的手微微颤抖。
"父亲，我该怎么做？"他低声问自己。自从父亲被李四杀害以来，他每晚都来这里。

门外传来脚步声。是王五，张三从小一起长大的兄弟。
"三哥，"王五说，"李四的人已经到镇上了。"
张三转过身，眼中闪过一丝决绝。"我知道了。"

第二章 雨中追杀

大雨滂沱。张三和李四在巷子里对峙。
"二十年前的事，你还记得吗？"李四冷笑，"你父亲欠我的，今天该还了。"
张三握紧手中的剑。"我父亲从未欠你任何东西。"
李四挥手，四名打手从暗处涌出。王五从屋顶跃下，挡在张三面前。
"三哥，我拖住他们，你快走！"

第三章 雪夜抉择

雪落在祠堂的屋顶上。张三独自跪在父亲灵前。
这三个月，他从一个懦弱的书生变成了手握长剑的复仇者。但此刻，他犹豫了。

门外，王五和李四的女儿小芳并肩站着。
"你要杀我父亲？"小芳问。
张三没有回答。他看着供桌上的家传宝剑——这把剑，父亲临死前都没来得及拔出。

最终他放下剑，走出祠堂。
"结束了。"
"""

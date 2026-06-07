"""
测试多轮对话记忆功能

在 PyCharm 中右键运行，或:
  cd backend && python test_memory.py

前提: 后端服务已启动 (uv run uvicorn app.api.main:app)
"""

import requests
import json
import sys

BASE = "http://localhost:8000"


def test_plan():
    """测试生成行程"""
    print("=" * 60)
    print("🧪 测试1: POST /api/trip/plan — 生成行程")
    print("=" * 60)

    payload = {
        "city": "北京",
        "start_date": "2026-06-01",
        "end_date": "2026-06-02",
        "travel_days": 2,
        "transportation": "公共交通",
        "accommodation": "经济型酒店",
        "preferences": ["历史文化"],
    }
    r = requests.post(f"{BASE}/api/trip/plan", json=payload, timeout=180)
    data = r.json()
    print(f"  HTTP {r.status_code}")
    print(f"  success: {data.get('success')}")
    print(f"  thread_id: {data.get('thread_id')}")

    if data.get("data"):
        plan = data["data"]
        print(f"  city: {plan.get('city')}")
        for d in plan.get("days", []):
            hotel = d.get("hotel") or {}
            hotel_name = hotel.get("name", "N/A")
            print(f"  Day {d['day_index']+1}: {len(d.get('attractions', []))} 景点, 酒店={hotel_name}")

    thread_id = data.get("thread_id")
    if thread_id:
        print("  ✅ 行程生成成功，获取到 thread_id")
    else:
        print("  ❌ 未获取到 thread_id")
    return thread_id


def test_modify(thread_id, modify_request, test_name):
    """测试修改行程"""
    print(f"\n{'='*60}")
    print(f"🧪 {test_name}: POST /api/trip/modify")
    print(f"   修改要求: {modify_request}")
    print("=" * 60)

    payload = {
        "thread_id": thread_id,
        "modify_request": modify_request,
    }
    r = requests.post(f"{BASE}/api/trip/modify", json=payload, timeout=180)
    data = r.json()
    print(f"  HTTP {r.status_code}")
    print(f"  success: {data.get('success')}")
    print(f"  message: {data.get('message')}")
    print(f"  conversation_round: {data.get('conversation_round')}")
    print(f"  remaining_rounds: {data.get('remaining_rounds')}")

    if data.get("data"):
        plan = data["data"]
        for d in plan.get("days", []):
            hotel = d.get("hotel") or {}
            hotel_name = hotel.get("name", "N/A")
            hotel_type = hotel.get("type", "N/A")
            print(f"  Day {d['day_index']+1}: 酒店={hotel_name} ({hotel_type})")

    if data.get("success"):
        print(f"  ✅ 修改成功")
    else:
        print(f"  ⚠️  修改返回非成功: {data.get('message')}")
    return data


def test_health():
    """测试健康检查"""
    print("=" * 60)
    print("🧪 测试0: GET /api/trip/health")
    print("=" * 60)
    r = requests.get(f"{BASE}/api/trip/health", timeout=10)
    print(f"  HTTP {r.status_code}")
    print(f"  {r.json()}")
    print("  ✅ 服务正常\n")


if __name__ == "__main__":
    test_health()

    # 测试1: 生成行程
    thread_id = test_plan()
    if not thread_id:
        print("\n❌ 未获取到 thread_id，终止测试")
        sys.exit(1)

    # 测试2: 第1轮修改 — 换酒店
    test_modify(thread_id,
                "把第一天的酒店换成五星级的北京饭店",
                "测试2 (第1轮修改)")

    # 测试3: 第2轮修改 — 加景点
    test_modify(thread_id,
                "第二天增加一个长城景点",
                "测试3 (第2轮修改)")

    # 测试4: 第3轮修改 — 改交通
    test_modify(thread_id,
                "把交通方式从公共交通改为自驾",
                "测试4 (第3轮修改)")

    # 测试5: 验证线程隔离 — 新 thread_id
    print(f"\n{'='*60}")
    print("🧪 测试5: 线程隔离验证")
    print("=" * 60)
    payload2 = {
        "city": "上海",
        "start_date": "2026-07-01",
        "end_date": "2026-07-02",
        "travel_days": 2,
        "transportation": "地铁",
        "accommodation": "青年旅舍",
        "preferences": ["美食"],
    }
    r = requests.post(f"{BASE}/api/trip/plan", json=payload2, timeout=180)
    thread_id2 = r.json().get("thread_id")
    print(f"  北京 thread_id: {thread_id}")
    print(f"  上海 thread_id: {thread_id2}")
    print(f"  线程隔离: {'✅ 不同线程互不干扰' if thread_id != thread_id2 else '❌ 线程ID重复'}")

    print(f"\n{'='*60}")
    print("🎉 全部测试完成")
    print("=" * 60)

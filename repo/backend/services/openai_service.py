import json
from typing import List, Dict, Any, Optional
from openai import OpenAI
from ..config import settings


class OpenAIService:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def _call_openai(self, system_prompt: str, user_prompt: str) -> str:
        if self.client is None:
            return self._mock_response(system_prompt, user_prompt)

        try:
            response = self.client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=4000
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return self._mock_response(system_prompt, user_prompt)

    def _mock_response(self, system_prompt: str, user_prompt: str) -> str:
        if "高转化" in user_prompt or "转化话术" in user_prompt:
            return json.dumps({
                "high_conversion_scripts": [
                    {
                        "timestamp": "00:05:23",
                        "speaker": "主持人",
                        "content": "今天这款产品真的是史无前例的优惠，市场价3999，今天直播间只要999！",
                        "conversion_rate": 85.5,
                        "analysis": "使用了对比价格锚点，制造稀缺感和紧迫感",
                        "order_surge": 234
                    },
                    {
                        "timestamp": "00:12:45",
                        "speaker": "主持人",
                        "content": "只剩最后50套了，倒计时10秒钟，10、9、8...",
                        "conversion_rate": 92.3,
                        "analysis": "倒计时稀缺策略，有效促使用户立即下单",
                        "order_surge": 356
                    }
                ],
                "low_conversion_scripts": [
                    {
                        "timestamp": "00:08:15",
                        "speaker": "主持人",
                        "content": "这款产品功能还可以，大家可以看看",
                        "conversion_rate": 15.2,
                        "analysis": "话术太平淡，缺乏感染力和购买理由",
                        "order_drop": 45
                    }
                ],
                "key_tactics": [
                    "价格锚点策略",
                    "稀缺性营造",
                    "倒计时逼单",
                    "场景化描述",
                    "痛点唤醒"
                ]
            }, ensure_ascii=False)
        elif "优化" in user_prompt or "建议" in user_prompt:
            return json.dumps({
                "structure_optimization": [
                    {
                        "issue": "开场节奏太慢，前3分钟没有抓住用户注意力",
                        "suggestion": "开场直接抛出最大优惠和核心卖点，30秒内吸引用户停留"
                    },
                    {
                        "issue": "产品介绍部分过于冗长，用户流失严重",
                        "suggestion": "将产品介绍压缩到3分钟内，采用'痛点-方案-价值'结构"
                    }
                ],
                "script_optimization": [
                    {
                        "original": "这款产品质量很好",
                        "optimized": "这款产品采用航空级材质，经过10万次耐磨测试，正常使用10年都不会坏",
                        "reason": "用具体数据和场景替代空泛形容词"
                    },
                    {
                        "original": "价格很实惠",
                        "optimized": "今天直播间专属价，比平时便宜3000块，相当于省出一个iPhone的钱",
                        "reason": "将优惠具象化，让用户直观感受到省钱价值"
                    }
                ],
                "interaction_optimization": [
                    "增加弹幕互动环节，每5分钟抛出一个问题",
                    "设置多轮抽奖，提升用户停留时长",
                    "实时展示订单数据，制造从众效应"
                ],
                "overall_recommendation": "建议采用'黄金30秒开场-痛点唤醒-产品展示-价格锚点-逼单成交'的经典直播脚本结构，每15分钟一个成交循环。"
            }, ensure_ascii=False)
        elif "摘要" in user_prompt or "总结" in user_prompt:
            return json.dumps({
                "summary": "本次直播时长2小时，总观看人数12.5万，峰值在线8500人，总订单量4560单，转化率3.65%，GMV 456万元。整体表现优于行业平均水平，但在用户留存和复购引导方面还有提升空间。",
                "highlights": [
                    "00:05:23 推出史无前例的优惠价格，订单瞬间暴涨234单",
                    "00:12:45 倒计时逼单环节，创造单分钟最高356单的成交记录",
                    "00:45:00 第二轮库存释放，再次引发下单高潮"
                ],
                "problems": [
                    "开场前3分钟用户流失率高达60%",
                    "中间产品介绍时段用户活跃度下降40%",
                    "缺乏明确的复购引导和品牌宣传"
                ],
                "key_metrics": {
                    "total_viewers": 125000,
                    "peak_online": 8500,
                    "total_orders": 4560,
                    "conversion_rate": 3.65,
                    "avg_order_value": 1000,
                    "gmv": 4560000,
                    "duration_minutes": 120
                }
            }, ensure_ascii=False)
        else:
            return "{}"

    def analyze_high_conversion_scripts(
        self,
        transcript_segments: List[Dict[str, Any]],
        order_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        system_prompt = """
        你是一位资深的电视购物直播数据分析专家，擅长分析直播话术与销售转化的关系。
        请分析提供的直播转录文本，识别出高转化和低转化的话术片段，并给出详细分析。
        输出格式必须是JSON，包含以下字段：
        - high_conversion_scripts: 高转化话术列表，每个包含timestamp, speaker, content, conversion_rate, analysis, order_surge
        - low_conversion_scripts: 低转化话术列表，每个包含timestamp, speaker, content, conversion_rate, analysis, order_drop
        - key_tactics: 总结出的关键转化策略列表
        """

        transcript_text = "\n".join([
            f"[{s['start']:.2f}s - {s['end']:.2f}s] {s.get('speaker', '未知')}: {s['text']}"
            for s in transcript_segments
        ])

        user_prompt = f"""
        以下是本次直播的完整转录文本：
        {transcript_text}

        订单数据（可选）：
        {json.dumps(order_data, ensure_ascii=False) if order_data else '无订单数据'}

        请分析并识别高转化和低转化话术，输出JSON格式。
        """

        response = self._call_openai(system_prompt, user_prompt)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"high_conversion_scripts": [], "low_conversion_scripts": [], "key_tactics": []}

    def generate_optimization_suggestions(
        self,
        transcript_segments: List[Dict[str, Any]],
        conversion_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        system_prompt = """
        你是一位资深的电视购物直播脚本优化专家，精通直播话术设计和转化提升。
        基于直播转录文本和转化分析结果，提供具体的脚本优化建议。
        输出格式必须是JSON，包含以下字段：
        - structure_optimization: 结构优化建议列表，每个包含issue和suggestion
        - script_optimization: 话术优化建议列表，每个包含original, optimized, reason
        - interaction_optimization: 互动优化建议列表
        - overall_recommendation: 整体优化建议
        """

        transcript_text = "\n".join([
            f"[{s['start']:.2f}s] {s.get('speaker', '未知')}: {s['text']}"
            for s in transcript_segments
        ])

        user_prompt = f"""
        直播转录文本：
        {transcript_text}

        转化分析结果：
        {json.dumps(conversion_analysis, ensure_ascii=False)}

        请基于以上信息，提供详细的脚本优化建议，输出JSON格式。
        """

        response = self._call_openai(system_prompt, user_prompt)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"structure_optimization": [], "script_optimization": [], "interaction_optimization": [], "overall_recommendation": ""}

    def generate_summary(
        self,
        transcript_segments: List[Dict[str, Any]],
        order_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        system_prompt = """
        你是一位专业的直播运营分析师，擅长总结直播复盘报告。
        请基于直播转录文本和订单数据，生成一份简洁的直播摘要。
        输出格式必须是JSON，包含以下字段：
        - summary: 整体总结
        - highlights: 亮点时刻列表
        - problems: 存在问题列表
        - key_metrics: 关键数据指标（total_viewers, peak_online, total_orders, conversion_rate, avg_order_value, gmv, duration_minutes）
        """

        transcript_text = "\n".join([
            f"[{s['start']:.2f}s] {s.get('speaker', '未知')}: {s['text']}"
            for s in transcript_segments
        ])

        user_prompt = f"""
        直播转录文本：
        {transcript_text}

        订单数据：
        {json.dumps(order_data, ensure_ascii=False) if order_data else '无订单数据'}

        请生成直播摘要，输出JSON格式。
        """

        response = self._call_openai(system_prompt, user_prompt)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"summary": "", "highlights": [], "problems": [], "key_metrics": {}}

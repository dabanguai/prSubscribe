from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from loguru import logger

from .chains import AnalysisChain
from ..core.config import get_settings


class CodeAnalysisAgent:
    def __init__(self):
        settings = get_settings()

        api_key = settings.openai_api_key
        if not api_key:
            raise ValueError("OpenAI API Key 未配置，请在配置页面设置 openai_api_key")

        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=api_key,
            base_url=settings.openai_base_url,
            temperature=settings.openai_temperature,
            max_tokens=settings.openai_max_tokens,
        )

        self.chain = AnalysisChain(
            llm=self.llm,
            chunk_size=4000,
            chunk_overlap=200
        )

        logger.info(f"CodeAnalysisAgent initialized with model: {settings.openai_model}")

    async def analyze(
        self,
        git_diff: str,
        return_risks: bool = True,
        use_chunking: bool = True,
        max_diff_length: int = 10000
    ) -> Dict[str, Any]:
        logger.info("Starting code analysis")

        if use_chunking and len(git_diff) > max_diff_length:
            logger.info(f"Diff too large ({len(git_diff)} chars), using chunking")
            result = await self.chain.analyze_large_diff(git_diff, return_risks)
        else:
            result = await self.chain.analyze_full(git_diff, return_risks)

        logger.info("Code analysis completed")
        return result

    def format_for_feishu_doc(
        self, 
        analysis_result: Dict[str, Any], 
        commits: Optional[List[dict]] = None,
        branch: str = ""
    ) -> str:
        summary = analysis_result.get("summary", "无")
        risks_raw = analysis_result.get("risks_raw", "")
        short_summary = analysis_result.get("short_summary", "")

        commit_section = ""
        if commits:
            commit_lines = []
            for commit in commits:
                commit_lines.append(
                    f"- `{commit['hash']}` {commit['subject']} ({commit['author']}, {commit['date']})"
                )
            commit_section = f"""
                ## 📦 提交记录 ({len(commits)} 个提交)

                {chr(10).join(commit_lines)}

                ---
                """

        doc_content = f"""# 代码变更分析报告

            ## 📋 概述
            {short_summary}
            
            **分支**: {branch or '默认分支'}
            {commit_section}
            ## 📝 详细分析
            
            {summary}
            
            ---
            
            ## ⚠️ 风险评估
            
            {risks_raw if risks_raw else "✅ 未发现明显风险"}
            
            ---
            
            *本报告由 AI 自动生成*
            """

        return doc_content

    def format_for_notification(self, analysis_result: Dict[str, Any], document_url: str = "") -> str:
        short_summary = analysis_result.get("short_summary", "")
        risks = analysis_result.get("risks", [])

        risk_emoji = "🔴" if any(r.get("level") == "high" for r in risks) else "🟡" if risks else "✅"
        risk_level = "高" if any(r.get("level") == "high" for r in risks) else "中" if risks else "低"

        message = f"""📊 代码变更分析报告

{short_summary}

---
{risk_emoji} 风险等级: {risk_level}
📄 文档: {document_url if document_url else "生成中..."}
"""

        return message

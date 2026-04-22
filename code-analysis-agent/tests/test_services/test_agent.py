import pytest
from unittest.mock import Mock, patch, AsyncMock

from agent.agent import CodeAnalysisAgent
from agent.chains import AnalysisChain


class TestCodeAnalysisAgent:
    @pytest.fixture
    @patch('src.agent.agent.get_settings')
    @patch('src.agent.agent.ChatOpenAI')
    def mock_agent(self, mock_llm_class, mock_settings):
        mock_settings.return_value.openai_model = "gpt-4"
        mock_settings.return_value.openai_api_key = "test_key"
        mock_settings.return_value.openai_base_url = "https://api.openai.com/v1"
        mock_settings.return_value.openai_temperature = 0.7
        mock_settings.return_value.openai_max_tokens = 4000

        agent = CodeAnalysisAgent()
        return agent

    def test_agent_initialization(self, mock_agent):
        assert mock_agent.llm is not None
        assert mock_agent.chain is not None

    @pytest.mark.asyncio
    @patch.object(AnalysisChain, 'analyze_full', new_callable=AsyncMock)
    async def test_analyze(self, mock_analyze, mock_agent):
        mock_analyze.return_value = {
            "summary": "Test summary",
            "risks": [{"level": "high", "description": "Test risk"}],
            "short_summary": "Short test summary",
            "risks_raw": "Test risks"
        }

        result = await mock_agent.analyze("test diff")

        assert result["summary"] == "Test summary"
        assert len(result["risks"]) == 1

    def test_format_for_feishu_doc(self, mock_agent):
        analysis_result = {
            "summary": "Detailed summary",
            "risks_raw": "Test risks",
            "short_summary": "Short summary"
        }

        doc = mock_agent.format_for_feishu_doc(analysis_result)

        assert "代码变更分析报告" in doc
        assert "Detailed summary" in doc

    def test_format_for_notification(self, mock_agent):
        analysis_result = {
            "short_summary": "Short summary",
            "risks": [{"level": "high", "description": "Test risk"}]
        }

        msg = mock_agent.format_for_notification(analysis_result, "http://test.doc")

        assert "Short summary" in msg
        assert "http://test.doc" in msg
        assert "🔴" in msg


class TestAnalysisChain:
    @pytest.fixture
    @patch('src.agent.chains.ChatOpenAI')
    def mock_chain(self, mock_llm_class):
        mock_llm = Mock()
        chain = AnalysisChain(llm=mock_llm)
        return chain

    def test_chain_initialization(self, mock_chain):
        assert mock_chain.llm is not None
        assert mock_chain.text_splitter is not None

    @patch('langchain.chains.LLMChain.ainvoke')
    @pytest.mark.asyncio
    async def test_create_summary_chain(self, mock_invoke, mock_chain):
        mock_invoke.return_value = {"text": "Test summary"}

        chain = mock_chain.create_summary_chain()
        result = await chain.ainvoke({"changes": "test changes"})

        assert result["text"] == "Test summary"

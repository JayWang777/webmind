"""检索模块测试 —— mock ChromaDB 和 embedding 模型"""

from retriever import Retriever


class TestRetrieverQuery:
    """Retriever.query 返回格式"""

    def test_query_返回格式化结果(self, mock_chroma):
        """query 应返回标准格式的文档列表"""
        mock_chroma.query.return_value = {
            "documents": [["文本A", "文本B"]],
            "metadatas": [[{"source": "src1", "chunk_id": 0},
                           {"source": "src1", "chunk_id": 1}]],
        }

        retriever = Retriever()
        docs = retriever.query("问题")

        assert len(docs) == 2
        assert docs[0]["text"] == "文本A"
        assert docs[0]["source"] == "src1"
        assert docs[0]["chunk_id"] == 0
        assert docs[1]["text"] == "文本B"
        assert docs[1]["chunk_id"] == 1

    def test_query_空结果返回空列表(self, mock_chroma):
        """没有匹配文档时返回空列表"""
        mock_chroma.query.return_value = {
            "documents": [[]],
            "metadatas": [[]],
        }
        docs = Retriever().query("问题")
        assert docs == []

    def test_query_传递source参数(self, mock_chroma):
        """传递 source 时 query 应带上 where 条件"""
        Retriever().query("问题", source="目标源")
        call_kwargs = mock_chroma.query.call_args[1]
        assert call_kwargs["where"] == {"source": "目标源"}

    def test_query_不传source时不带where(self, mock_chroma):
        """不传 source 时 query 不应带 where 条件"""
        Retriever().query("问题")
        call_kwargs = mock_chroma.query.call_args[1]
        assert "where" not in call_kwargs


class TestRetrieverManage:
    """Retriever 增删改操作"""

    def test_add_documents_调用embed和add(self, mock_chroma):
        """add_documents 应调用 embedding 后写入 chromadb"""
        chunks = [
            {"text": "内容A", "metadata": {"source": "src", "chunk_id": 0}},
            {"text": "内容B", "metadata": {"source": "src", "chunk_id": 1}},
        ]
        Retriever().add_documents(chunks)
        # 确认调用了 collection.add
        mock_chroma.add.assert_called_once()
        call_args = mock_chroma.add.call_args[1]
        assert call_args["documents"] == ["内容A", "内容B"]

    def test_remove_source(self, mock_chroma):
        """remove_source 应调用 delete(where=)"""
        Retriever().remove_source("目标源")
        mock_chroma.delete.assert_called_once_with(where={"source": "目标源"})

    def test_reset_删除并重建集合(self, mock_chroma):
        """reset 应删除原集合后重建新集合"""
        retriever = Retriever()
        retriever.reset()
        # 确认删除了集合（client 是 retriever 内部的 PersistentClient mock）
        retriever.client.delete_collection.assert_called_once()

    def test_is_empty_true(self, mock_chroma):
        mock_chroma.count.return_value = 0
        assert Retriever().is_empty is True

    def test_is_empty_false(self, mock_chroma):
        mock_chroma.count.return_value = 5
        assert Retriever().is_empty is False

    def test_get_sources_去重(self, mock_chroma):
        """get_sources 应返回去重排序后的来源列表"""
        mock_chroma.get.return_value = {
            "documents": ["a", "b", "c"],
            "metadatas": [
                {"source": "源B"},
                {"source": "源A"},
                {"source": "源B"},
            ],
            "ids": ["0", "1", "2"],
        }
        sources = Retriever().get_sources()
        assert sources == ["源A", "源B"]

"""Tests for Materialize relation type definitions."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.relation.relation_types import MaterializeRelationType


class TestMaterializeRelationType:
    def test_materialize_specific_types(self):
        specific = MaterializeRelationType.materialize_specific_types()
        assert MaterializeRelationType.SOURCE in specific
        assert MaterializeRelationType.SOURCE_TABLE in specific
        assert MaterializeRelationType.SINK in specific
        assert MaterializeRelationType.VIEW not in specific

    def test_indexable_types(self):
        indexable = MaterializeRelationType.indexable_types()
        assert MaterializeRelationType.MATERIALIZED_VIEW in indexable
        assert MaterializeRelationType.VIEW in indexable
        assert MaterializeRelationType.SINK not in indexable

    def test_is_materialized_view(self):
        assert MaterializeRelationType.MATERIALIZED_VIEW.is_materialized_view
        assert not MaterializeRelationType.VIEW.is_materialized_view

    def test_is_source(self):
        assert MaterializeRelationType.SOURCE.is_source
        assert not MaterializeRelationType.VIEW.is_source

    def test_is_sink(self):
        assert MaterializeRelationType.SINK.is_sink
        assert not MaterializeRelationType.VIEW.is_sink

    def test_enum_values(self):
        assert MaterializeRelationType.TABLE.value == "table"
        assert MaterializeRelationType.MATERIALIZED_VIEW.value == "materialized_view"
        assert MaterializeRelationType.SOURCE.value == "source"

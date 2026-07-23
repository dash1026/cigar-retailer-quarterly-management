from decimal import Decimal

from app.api.v1.records import RESULT_COLUMNS, format_decimal, format_final_score


def test_result_columns_match_reference_workbook_plus_market_department():
    assert len(RESULT_COLUMNS) == 39
    assert [label for label, _ in RESULT_COLUMNS] == [
        "执行日期",
        "上次测档日期",
        "客户编码",
        "客户名称",
        "市场部",
        "所属部门",
        "所属营销线路",
        "总得分",
        "雪茄测算档位",
        "当前卷烟档位",
        "雪茄当前档位",
        "雪茄上次档位",
        "购进量",
        "指标得分",
        "品鉴区面积",
        "指标得分",
        "国产中高端雪茄烟购进金额",
        "指标得分",
        "经营规格数",
        "指标得分",
        "陈列区面积",
        "指标得分",
        "是否具有展示区",
        "指标得分",
        "储养设施",
        "指标得分",
        "购进金额",
        "指标得分",
        "专业经营能力",
        "指标得分",
        "客户信用等级",
        "诚信等级得分",
        "四项指标合计",
        "经营能力得分(60%)",
        "最终得分",
        "客户基础信息匹配状态",
        "终端类型",
        "年份",
        "季度",
    ]


def test_decimal_format_preserves_business_precision_without_trailing_zeroes():
    assert format_decimal(Decimal("100")) == "100"
    assert format_decimal(Decimal("39.433304380000")) == "39.43330438"
    assert format_decimal(Decimal("0.000000000000")) == "0"
    assert format_final_score(Decimal("33")) == "33.000"
    assert format_final_score(Decimal("39.43330438")) == "39.433"
    assert format_final_score(Decimal("10.15274659")) == "10.153"

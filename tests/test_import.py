def test_package_can_be_imported() -> None:
    import quant_research

    assert quant_research.__name__ == "quant_research"

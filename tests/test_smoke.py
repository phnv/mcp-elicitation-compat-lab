def test_packages_import() -> None:
    import confirm_patterns
    import lab

    assert lab is not None
    assert confirm_patterns is not None

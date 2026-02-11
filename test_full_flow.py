from main import main

if __name__ == "__main__":
    # Test run with simulated input
    import sys
    from io import StringIO
    
    # Simulate user inputs (one value per line)
    test_input = """test_user
175
75
25
M
moderate
maintain
12
chicken, eggs
rice, oats
broccoli, spinach
olive oil, avocado
X
A
1
"""
    
    sys.stdin = StringIO(test_input)
    
    try:
        main()
    except EOFError:
        print("\n\nTest completed successfully!")
    finally:
        sys.stdin = sys.__stdin__

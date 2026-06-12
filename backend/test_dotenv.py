try:
    from dotenv import load_dotenv
    print("Successfully imported dotenv!")
    load_dotenv()
    print("Successfully loaded dotenv!")
except Exception as e:
    print(f"Error: {e}")
    import sys
    print("Python path:")
    for path in sys.path:
        print(f"  {path}")

import sys
from agent.loop import Agent

def main():
    q = " ".join(sys.argv[1:]) or "Hello agent"
    print(Agent().run(q))

if __name__ == "__main__":
    main()

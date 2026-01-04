# Sample Python file 1 - Original
# This is a factorial calculator

def calculate_factorial(number):
    """Calculate factorial of a number."""
    if number < 0:
        return None
    if number == 0 or number == 1:
        return 1
    
    result = 1
    for i in range(2, number + 1):
        result = result * i
    
    return result


def is_prime(num):
    """Check if a number is prime."""
    if num < 2:
        return False
    
    for i in range(2, int(num ** 0.5) + 1):
        if num % i == 0:
            return False
    
    return True


def fibonacci_sequence(n):
    """Generate Fibonacci sequence up to n terms."""
    if n <= 0:
        return []
    if n == 1:
        return [0]
    
    sequence = [0, 1]
    while len(sequence) < n:
        next_num = sequence[-1] + sequence[-2]
        sequence.append(next_num)
    
    return sequence


def main():
    # Test factorial
    print("Factorial of 5:", calculate_factorial(5))
    
    # Test prime
    print("Is 17 prime?", is_prime(17))
    
    # Test fibonacci
    print("First 10 Fibonacci numbers:", fibonacci_sequence(10))


if __name__ == "__main__":
    main()

# Sample Python file 3 - Different implementation
# Mathematical utilities with different approach

import math


def factorial(n):
    """Calculate factorial using recursion."""
    if n < 0:
        raise ValueError("Factorial not defined for negative numbers")
    if n <= 1:
        return 1
    return n * factorial(n - 1)


def is_prime_optimized(n):
    """
    Check primality using 6k±1 optimization.
    All primes > 3 are of the form 6k±1.
    """
    if n <= 1:
        return False
    if n <= 3:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    
    return True


def fibonacci_generator(n):
    """Generate Fibonacci using generator."""
    a, b = 0, 1
    count = 0
    
    while count < n:
        yield a
        a, b = b, a + b
        count += 1


def calculate_sum_of_digits(number):
    """Calculate sum of digits in a number."""
    total = 0
    number = abs(number)
    
    while number > 0:
        total += number % 10
        number //= 10
    
    return total


def main():
    # Different tests
    print("Factorial of 5:", factorial(5))
    print("Is 17 prime?", is_prime_optimized(17))
    print("Fibonacci sequence:", list(fibonacci_generator(10)))
    print("Sum of digits in 12345:", calculate_sum_of_digits(12345))


if __name__ == "__main__":
    main()

# Sample Python file 2 - Modified (variable names changed)
# This is a factorial program

def compute_fact(n):
    """Compute factorial of a given number."""
    if n < 0:
        return None
    if n == 0 or n == 1:
        return 1
    
    answer = 1
    for x in range(2, n + 1):
        answer = answer * x
    
    return answer


def check_prime(number):
    """Determine if a number is prime."""
    if number < 2:
        return False
    
    for x in range(2, int(number ** 0.5) + 1):
        if number % x == 0:
            return False
    
    return True


def get_fibonacci(count):
    """Get Fibonacci sequence with count terms."""
    if count <= 0:
        return []
    if count == 1:
        return [0]
    
    fib_list = [0, 1]
    while len(fib_list) < count:
        new_value = fib_list[-1] + fib_list[-2]
        fib_list.append(new_value)
    
    return fib_list


def run():
    # Calculate factorial
    print("Factorial of 5:", compute_fact(5))
    
    # Check prime number
    print("Is 17 prime?", check_prime(17))
    
    # Generate fibonacci
    print("First 10 Fibonacci numbers:", get_fibonacci(10))


if __name__ == "__main__":
    run()

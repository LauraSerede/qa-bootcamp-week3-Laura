# A function is a block of code which only runs when it is called.
# In Python we don't use curly brackets, we use indentation.

# Create function (with a default argument)
def sayHello(name='Sam'):
    print(f'Hello {name}')

sayHello()
sayHello('Laura')


# Return values
def getSum(num1, num2):
    total = num1 + num2
    return total

print(getSum(10, 3))


# A lambda function is a small anonymous function.
# It can take any number of arguments but only has one expression.
# Very similar to JS arrow functions.
getSumLambda = lambda num1, num2: num1 + num2

print(getSumLambda(10, 3))
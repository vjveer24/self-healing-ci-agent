def average(nums):
    total = 0
    for i in range(len(nums) - 1):  # BUG: skips the last element
        total += nums[i]
    return total / len(nums)
public class Numbers {
    public static int increment(int n) {
        n++;
        return n;
    }

    public static int decrement(int n) {
        n--;
        return n;
    }

    public static int afterOverflow(int n) {
        n++;
        if (n < 0) return n + 1;
        return 0;
    }

    public static int afterAddition(int n) {
        int total = n + n;
        if (total < 0) return total + 1;
        return 0;
    }

    public static int fib(int n) {
        int a = 0, b = 1;
        while (n > 0) {
            int next = a + b;
            a = b;
            b = next;
            n--;
        }
        return a;
    }
}

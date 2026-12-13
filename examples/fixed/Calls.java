public class Calls {
    public static int next(int n) {
        return n + 1;
    }

    public static int twoCalls(int n) {
        int first = next(n);
        return first + next(n + 1);
    }

    public static int sumRecursive(int n) {
        if (n <= 0) return 0;
        return n + sumRecursive(n - 1);
    }
}

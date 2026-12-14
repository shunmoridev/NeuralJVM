import java.util.Arrays;

public class Oracle {
    public static void main(String[] args) {
        int[][] pairs = {
            {3, 5}, {5, 3}, {8, 3}, {0, 0}, {-5, -3}, {-3, 5},
            {Integer.MIN_VALUE, Integer.MAX_VALUE}, {Integer.MAX_VALUE, Integer.MIN_VALUE},
            {Integer.MIN_VALUE, -1}, {Integer.MAX_VALUE, 1}
        };
        for (int[] pair : pairs) {
            int a = pair[0], b = pair[1];
            System.out.println("pair " + a + " " + b + " " + Arithmetic.add(a, b)
                + " " + Arithmetic.subtract(a, b) + " " + Arithmetic.max(a, b));
        }
        int[] bounds = {Integer.MIN_VALUE, Integer.MIN_VALUE + 1, -1073741825,
                        -1073741824, -1, 0, 1, 1073741823, 1073741824, Integer.MAX_VALUE};
        for (int n : bounds) {
            System.out.println("int " + n + " " + Methods.twice(n) + " " + Numbers.increment(n)
                + " " + Numbers.decrement(n) + " " + Numbers.afterOverflow(n)
                + " " + Numbers.afterAddition(n) + " " + Calls.twoCalls(n));
        }
        for (int n = 0; n <= 47; n++) {
            System.out.println("fib " + n + " " + Numbers.fib(n));
        }
        for (int n = -1; n <= 32; n++) {
            System.out.println("rec " + n + " " + Calls.sumRecursive(n) + " " + Sum.sum(n));
        }
        for (int[] a : new int[][] {{}, {1}, {3,-2,3,1}, {5,4,3,2,1},
                                     {Integer.MAX_VALUE,0,Integer.MIN_VALUE}}) {
            System.out.println("sort " + Arrays.toString(a) + "|" + Arrays.toString(ArrayOps.sort(a)));
        }
        System.out.println("separate " + ArrayOps.separate(new int[]{0}, new int[]{0}));
    }
}

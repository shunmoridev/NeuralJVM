public class ArrayOps {
    public static int[] sort(int[] a) {
        int i = 1;
        while (i < a.length) {
            if (i > 0 && a[i - 1] > a[i]) {
                int tmp = a[i];
                a[i] = a[i - 1];
                a[i - 1] = tmp;
                i--;
            } else {
                i++;
            }
        }
        return a;
    }

    public static int separate(int[] a, int[] b) {
        a[0] = 7;
        b[0] = 3;
        return a[0] - b[0];
    }

    public static int get(int[] a, int i) {
        return a[i];
    }

    public static int[] put(int[] a, int i) {
        a[i] = 9;
        return a;
    }
}

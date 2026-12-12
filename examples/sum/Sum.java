public class Sum {
    public static int sum(int n) {
        int total = 0;
        while (n > 0) {
            total += n;
            n--;
        }
        return total;
    }

    public static void main(String[] args) {
        for (String arg : args) {
            System.out.println(sum(Integer.parseInt(arg)));
        }
    }
}

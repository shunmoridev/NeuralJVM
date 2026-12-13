public class Reference {
    public static void main(String[] args) {
        for (int n = -512; n <= 500; n++) {
            System.out.println(Methods.twice(n) + " " + Methods.positive(n) + " " + Sum.sum(n));
        }
    }
}
